"""Clean EMBER 2017v2 and EMBER 2018 Parquet files and prevent train-test leakage.

Steps:
  1. Load EMBER 2017 / 2018 Parquet files
  2. Remove unlabeled samples (label == -1)
  3. Deduplicate by sha256 within each split and across splits (keep older era first,
     and test > train within same era to prevent train-test leakage)
  4. Verify all 2,381 EMBER v2 features exist and contain no NaN/Inf
  5. Save cleaned Parquet files + cleaning_manifest.json
"""

from __future__ import annotations

import argparse
import gc
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

NUM_FEATURES = 2381
FEATURE_COLS = [f"feature_{i:04d}" for i in range(NUM_FEATURES)]


def _clean_single_df(
    name: str,
    df: pd.DataFrame,
    seen_hashes: set[str],
) -> tuple[pd.DataFrame, dict]:
    """Clean a single EMBER DataFrame in-place-friendly manner and update `seen_hashes`."""
    initial_rows = len(df)
    out = df[df["label"] != -1].reset_index(drop=True)
    unlabeled_removed = initial_rows - len(out)

    before_within = len(out)
    out = out.drop_duplicates(subset=["sha256"], keep="first").reset_index(drop=True)
    within_dups = before_within - len(out)

    cross_mask = out["sha256"].isin(seen_hashes)
    cross_dups = int(cross_mask.sum())
    if cross_dups > 0:
        out = out.loc[~cross_mask].reset_index(drop=True)
    seen_hashes.update(out["sha256"].tolist())

    missing_feats = [c for c in FEATURE_COLS if c not in out.columns]
    if missing_feats:
        raise ValueError(f"{name}: missing {len(missing_feats)} EMBER features (e.g., {missing_feats[:3]})")

    feat_vals = out[FEATURE_COLS].to_numpy(dtype=np.float32, copy=False)
    nan_count = int(np.isnan(feat_vals).sum())
    inf_count = int(np.isinf(feat_vals).sum())
    if nan_count > 0 or inf_count > 0:
        raise ValueError(f"{name}: found {nan_count} NaNs and {inf_count} Infs in features")

    out["label"] = out["label"].astype(np.int8)
    counts = Counter(out["label"].tolist())
    stats = {
        "initial_rows": initial_rows,
        "unlabeled_removed": unlabeled_removed,
        "within_split_duplicates_removed": within_dups,
        "cross_split_duplicates_removed": cross_dups,
        "final_rows": len(out),
        "benign_count": int(counts.get(0, 0)),
        "malware_count": int(counts.get(1, 0)),
    }
    return out, stats


def clean_ember_datasets(datasets: dict[str, pd.DataFrame]) -> tuple[dict[str, pd.DataFrame], dict]:
    """Clean a mapping of {split_name: DataFrame} in priority order (earliest/test kept first)."""
    report: dict = {
        "cleaned_at_utc": datetime.now(timezone.utc).isoformat(),
        "steps": {},
    }

    cleaned: dict[str, pd.DataFrame] = {}
    seen_hashes: set[str] = set()

    for name, df in datasets.items():
        out, stats = _clean_single_df(name, df, seen_hashes)
        cleaned[name] = out
        report["steps"][name] = stats

    return cleaned, report


def _clean_parquet_streaming(
    name: str,
    in_path: Path,
    out_path: Path,
    seen_hashes: set[str],
) -> dict:
    """Stream-clean a Parquet file row-group by row-group to keep RAM usage < 1 GB."""
    pf = pq.ParquetFile(in_path)
    schema = pf.schema_arrow
    col_names = schema.names
    missing_feats = [c for c in FEATURE_COLS if c not in col_names]
    if missing_feats:
        raise ValueError(f"{name}: missing {len(missing_feats)} EMBER features (e.g., {missing_feats[:3]})")

    initial_rows = 0
    unlabeled_removed = 0
    within_dups = 0
    cross_dups = 0
    final_rows = 0
    benign_count = 0
    malware_count = 0
    local_hashes: set[str] = set()

    out_path.parent.mkdir(parents=True, exist_ok=True)
    with pq.ParquetWriter(out_path, schema, compression="snappy") as writer:
        for rg_idx in range(pf.num_row_groups):
            table = pf.read_row_group(rg_idx)
            initial_rows += table.num_rows

            labels = table["label"].to_numpy(zero_copy_only=False)
            hashes = table["sha256"].to_pylist()

            keep_indices: list[int] = []
            for i, (lbl, h) in enumerate(zip(labels, hashes)):
                if lbl == -1:
                    unlabeled_removed += 1
                    continue
                if h in local_hashes:
                    within_dups += 1
                    continue
                if h in seen_hashes:
                    cross_dups += 1
                    continue
                local_hashes.add(h)
                keep_indices.append(i)
                if lbl == 0:
                    benign_count += 1
                elif lbl == 1:
                    malware_count += 1

            if not keep_indices:
                continue

            filtered = table.take(keep_indices)
            # Validate no NaN/Inf in feature columns
            for col in FEATURE_COLS:
                arr = filtered[col].to_numpy(zero_copy_only=False)
                if np.isnan(arr).any() or np.isinf(arr).any():
                    raise ValueError(f"{name}: found NaN/Inf in {col} (row group {rg_idx})")

            writer.write_table(filtered)
            final_rows += len(keep_indices)

    seen_hashes.update(local_hashes)
    return {
        "initial_rows": initial_rows,
        "unlabeled_removed": unlabeled_removed,
        "within_split_duplicates_removed": within_dups,
        "cross_split_duplicates_removed": cross_dups,
        "final_rows": final_rows,
        "benign_count": benign_count,
        "malware_count": malware_count,
        "output_path": str(out_path),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Clean EMBER 2017 & 2018 Parquet datasets")
    parser.add_argument("--ember2017", type=Path, required=True, help="Path to EMBER 2017 parquet")
    parser.add_argument("--ember2018", type=Path, required=True, help="Path to EMBER 2018 parquet")
    parser.add_argument("--output_dir", type=Path, default=Path("data/cleaned"))
    args = parser.parse_args()

    args.output_dir.mkdir(parents=True, exist_ok=True)
    report: dict = {
        "cleaned_at_utc": datetime.now(timezone.utc).isoformat(),
        "steps": {},
    }
    seen_hashes: set[str] = set()

    for name, in_path in [("ember2017", args.ember2017), ("ember2018", args.ember2018)]:
        print(f"Streaming clean {name} from {in_path} ...")
        out_path = args.output_dir / f"{name}_cleaned.parquet"
        stats = _clean_parquet_streaming(name, in_path, out_path, seen_hashes)
        report["steps"][name] = stats
        print(f"Saved {stats['final_rows']:,} rows -> {out_path}")

    manifest_path = args.output_dir / "cleaning_manifest.json"
    manifest_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"Cleaning complete. Report saved to {manifest_path}")


if __name__ == "__main__":
    main()
