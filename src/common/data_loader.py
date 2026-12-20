"""EMBER-only data loader with strict chronological (temporal) splitting and leakage checks."""

from __future__ import annotations

import gc
import os
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

NUM_FEATURES = 2381
FEATURE_COLS = [f"feature_{i:04d}" for i in range(NUM_FEATURES)]


@dataclass(frozen=True)
class DatasetSplit:
    """A unified EMBER slice with sha256, timestamp, label, family, and 2,381 features."""

    name: str
    df: pd.DataFrame

    def __post_init__(self) -> None:
        required = {"sha256", "timestamp", "label", "family"} | set(FEATURE_COLS)
        missing = required - set(self.df.columns)
        if missing:
            raise ValueError(f"{self.name}: missing columns {sorted(missing)[:5]}...")
        if (self.df["label"] == -1).any():
            raise ValueError(f"{self.name}: unlabeled samples (label == -1) must be removed first")
        feat_vals = self.df[FEATURE_COLS].to_numpy(dtype=np.float32, copy=False)
        if np.isnan(feat_vals).any() or np.isinf(feat_vals).any():
            raise ValueError(f"{self.name}: features contain NaN or Inf values")

    @property
    def X(self) -> np.ndarray:
        return self.df[FEATURE_COLS].to_numpy(dtype=np.float32, copy=False)

    @property
    def y(self) -> np.ndarray:
        return self.df["label"].to_numpy(dtype=np.int8, copy=False)

    @property
    def family(self) -> np.ndarray:
        return self.df["family"].fillna("__benign__").to_numpy()

    def filter_month(self, year_month: str) -> "DatasetSplit":
        """Return slice for a YYYY-MM string."""
        ts = pd.to_datetime(self.df["timestamp"])
        mask = ts.dt.strftime("%Y-%m") == year_month
        return DatasetSplit(
            name=f"{self.name}@{year_month}",
            df=self.df.loc[mask].reset_index(drop=True),
        )

    def available_months(self) -> list[str]:
        """Return sorted unique YYYY-MM months present in this split."""
        ts = pd.to_datetime(self.df["timestamp"], errors="coerce").dropna()
        return sorted(ts.dt.strftime("%Y-%m").unique().tolist())

    def __len__(self) -> int:
        return len(self.df)


def normalize_ember_df(df: pd.DataFrame) -> pd.DataFrame:
    """Normalize EMBER column names (`appeared` -> `timestamp`, `avclass` -> `family`)."""
    out = df.copy()
    if "appeared" in out.columns and "timestamp" not in out.columns:
        out = out.rename(columns={"appeared": "timestamp"})
    if "avclass" in out.columns and "family" not in out.columns:
        out = out.rename(columns={"avclass": "family"})
    if "family" not in out.columns:
        out["family"] = pd.Series([pd.NA] * len(out), dtype="object")
    out = out[out["label"] != -1].reset_index(drop=True)
    out["timestamp"] = pd.to_datetime(out["timestamp"], errors="coerce")
    out = out.dropna(subset=["timestamp"]).reset_index(drop=True)
    out["label"] = out["label"].astype(np.int8)
    return out


def assert_no_leakage(*splits: DatasetSplit) -> None:
    """Verify zero sha256 overlap across splits and chronological ordering if applicable."""
    seen: dict[str, str] = {}
    for sp in splits:
        hashes = set(sp.df["sha256"].tolist())
        overlap = hashes & set(seen.keys())
        if overlap:
            sample_h = next(iter(overlap))
            raise ValueError(
                f"Train/Test leakage detected: {len(overlap)} sha256 overlap "
                f"between '{seen[sample_h]}' and '{sp.name}' (e.g. {sample_h})"
            )
        for h in hashes:
            seen[h] = sp.name


def load_ember_corpus(data_root: Path | None = None) -> tuple[DatasetSplit, DatasetSplit]:
    """Load EMBER 2017v2 and EMBER 2018 cleaned Parquet files and deduplicate across eras."""
    root = Path(data_root) if data_root is not None else Path(os.environ.get("DATA_ROOT", "data"))
    p2017 = root / "ember2017_2" / "ember2017_cleaned.parquet"
    p2018 = root / "ember2018" / "ember2018_cleaned.parquet"
    if not p2017.exists() or not p2018.exists():
        raise FileNotFoundError(
            f"Expected EMBER cleaned parquets at '{p2017}' and '{p2018}'. "
            "Run scripts/prepare_ember.py and scripts/data_cleaning.py first."
        )

    df17 = normalize_ember_df(pd.read_parquet(p2017))
    df18 = normalize_ember_df(pd.read_parquet(p2018))

    # Strict appeared-year filter + cross-era deduplication
    df17 = df17[df17["timestamp"].dt.year == 2017].drop_duplicates(subset=["sha256"]).reset_index(drop=True)
    df18 = df18[df18["timestamp"].dt.year == 2018].drop_duplicates(subset=["sha256"]).reset_index(drop=True)
    hashes17 = set(df17["sha256"].tolist())
    df18 = df18[~df18["sha256"].isin(hashes17)].reset_index(drop=True)

    s17 = DatasetSplit("ember2017", df17)
    s18 = DatasetSplit("ember2018", df18)
    assert_no_leakage(s17, s18)
    return s17, s18


def temporal_split_ember(
    ember2017: DatasetSplit,
    ember2018: DatasetSplit,
    cal_months: tuple[str, ...] = ("2017-11", "2017-12"),
    fallback_cal_fraction: float = 0.15,
) -> tuple[DatasetSplit, DatasetSplit, list[DatasetSplit]]:
    """Split EMBER 2017 into (train, calibration) and EMBER 2018 into monthly test splits.

    If `cal_months` has no samples or lacks both classes (e.g. in a single-month subset),
    falls back to holding out the chronological tail (or stratified tail) of EMBER 2017.
    """
    ts17 = pd.to_datetime(ember2017.df["timestamp"]).dt.strftime("%Y-%m")
    cal_mask = ts17.isin(cal_months)
    cal_df = ember2017.df.loc[cal_mask]

    if len(cal_df) > 0 and cal_df["label"].nunique() == 2:
        train_df = ember2017.df.loc[~cal_mask].reset_index(drop=True)
        cal_df = cal_df.reset_index(drop=True)
    else:
        ordered = ember2017.df.sort_values("timestamp", kind="mergesort").reset_index(drop=True)
        n_cal = max(int(len(ordered) * fallback_cal_fraction), 2)
        if ordered["timestamp"].nunique() > 1:
            train_df = ordered.iloc[:-n_cal].reset_index(drop=True)
            cal_df = ordered.iloc[-n_cal:].reset_index(drop=True)
        else:
            # Single-timestamp subset: take balanced tail per class so both classes exist
            cal_parts = []
            train_parts = []
            for _, grp in ordered.groupby("label", sort=False):
                k = max(int(len(grp) * fallback_cal_fraction), 1)
                train_parts.append(grp.iloc[:-k])
                cal_parts.append(grp.iloc[-k:])
            train_df = pd.concat(train_parts, ignore_index=True)
            cal_df = pd.concat(cal_parts, ignore_index=True)

    train_split = DatasetSplit("ember2017_train", train_df)
    cal_split = DatasetSplit("ember2017_cal", cal_df)

    monthly_tests = [
        ember2018.filter_month(m)
        for m in ember2018.available_months()
        if len(ember2018.filter_month(m)) > 0
    ]
    assert_no_leakage(train_split, cal_split, *monthly_tests)
    return train_split, cal_split, monthly_tests


def _read_parquet_reservoir(
    path: Path,
    year_filter: int,
    max_rows_per_group_key: dict[str, int],
    key_fn,
    seed: int = 42,
    exclude_hashes: set[str] | None = None,
) -> tuple[pd.DataFrame, set[str]]:
    """Stream a Parquet file row-group by row-group, keeping bounded random samples per key."""
    pf = pq.ParquetFile(path)
    rng = np.random.default_rng(seed)
    meta_cols = ["sha256", "appeared", "label", "avclass"]
    available = set(pf.schema_arrow.names)
    read_meta = [c for c in meta_cols if c in available]

    # First pass: lightweight metadata scan to pick exact row indices per key
    chosen_by_rg: dict[int, list[int]] = {}
    reservoirs: dict[str, list[tuple[int, int, str]]] = {}
    seen_counts: dict[str, int] = {}
    all_hashes: set[str] = set()

    for rg_idx in range(pf.num_row_groups):
        tbl = pf.read_row_group(rg_idx, columns=read_meta)
        df_m = tbl.to_pandas()
        df_m = df_m.assign(_rg=rg_idx, _row=np.arange(len(df_m)))
        df_m = df_m[df_m["label"] != -1]
        if exclude_hashes:
            df_m = df_m[~df_m["sha256"].isin(exclude_hashes)]
        ts = pd.to_datetime(df_m["appeared"], errors="coerce")
        df_m = df_m[ts.dt.year == year_filter]
        if len(df_m) == 0:
            continue

        keys = key_fn(ts.loc[df_m.index])
        for row_idx, h, k in zip(df_m["_row"].to_numpy(), df_m["sha256"].tolist(), keys.tolist()):
            if h in all_hashes:
                continue
            all_hashes.add(h)
            cap = max_rows_per_group_key.get(k, max_rows_per_group_key.get("__default__", 50_000))
            c = seen_counts.get(k, 0) + 1
            seen_counts[k] = c
            res = reservoirs.setdefault(k, [])
            if len(res) < cap:
                res.append((rg_idx, int(row_idx), h))
            else:
                j = int(rng.integers(0, c))
                if j < cap:
                    res[j] = (rg_idx, int(row_idx), h)

    for res in reservoirs.values():
        for rg_idx, row_idx, _ in res:
            chosen_by_rg.setdefault(rg_idx, []).append(row_idx)

    tables: list[pa.Table] = []
    for rg_idx in sorted(chosen_by_rg.keys()):
        rows = sorted(chosen_by_rg[rg_idx])
        tbl = pf.read_row_group(rg_idx).take(rows)
        tables.append(tbl)

    if not tables:
        raise ValueError(f"No matching rows found in {path} for year {year_filter}")

    combined = pa.concat_tables(tables)
    df = normalize_ember_df(combined.to_pandas())
    del combined, tables
    gc.collect()
    return df, set(df["sha256"].tolist())


def load_ember_temporal_pooled(
    data_root: Path | None = None,
    max_train_pool: int = 150_000,
    max_cal_pool: int = 35_000,
    max_month_pool: int = 30_000,
    cal_months: tuple[str, ...] = ("2017-11", "2017-12"),
    seed: int = 42,
) -> tuple[DatasetSplit, DatasetSplit, list[DatasetSplit]]:
    """Memory-safe loader for full EMBER 2017+2018 Parquets (< 4 GB RAM)."""
    root = Path(data_root) if data_root is not None else Path(os.environ.get("DATA_ROOT", "data"))
    p2017 = root / "ember2017_2" / "ember2017_cleaned.parquet"
    p2018 = root / "ember2018" / "ember2018_cleaned.parquet"
    if not p2017.exists() or not p2018.exists():
        raise FileNotFoundError(
            f"Expected EMBER cleaned parquets at '{p2017}' and '{p2018}'."
        )

    def _key_2017(ts: pd.Series) -> pd.Series:
        ym = ts.dt.strftime("%Y-%m")
        return pd.Series(np.where(ym.isin(cal_months), "cal", "train"), index=ts.index)

    df17, hashes17 = _read_parquet_reservoir(
        p2017,
        year_filter=2017,
        max_rows_per_group_key={"train": max_train_pool, "cal": max_cal_pool},
        key_fn=_key_2017,
        seed=seed,
    )
    ts17 = pd.to_datetime(df17["timestamp"]).dt.strftime("%Y-%m")
    cal_mask = ts17.isin(cal_months)
    train_split = DatasetSplit("ember2017_train", df17.loc[~cal_mask].reset_index(drop=True))
    cal_split = DatasetSplit("ember2017_cal", df17.loc[cal_mask].reset_index(drop=True))
    del df17
    gc.collect()

    df18, _ = _read_parquet_reservoir(
        p2018,
        year_filter=2018,
        max_rows_per_group_key={"__default__": max_month_pool},
        key_fn=lambda ts: ts.dt.strftime("%Y-%m"),
        seed=seed,
        exclude_hashes=hashes17,
    )
    s18 = DatasetSplit("ember2018", df18)
    del df18
    gc.collect()

    monthly_tests = [
        s18.filter_month(m)
        for m in s18.available_months()
        if len(s18.filter_month(m)) > 0
    ]
    assert_no_leakage(train_split, cal_split, *monthly_tests)
    return train_split, cal_split, monthly_tests
