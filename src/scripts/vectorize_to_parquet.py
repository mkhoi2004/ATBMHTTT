"""Extract EMBER .tar.bz2 archives and stream-vectorize JSONL files into Parquet format.

Reads raw JSONL files (`train_features_*.jsonl`, `test_features.jsonl`), extracts
2,381 EMBER v2 features using `PEFeatureExtractor(2)` from `external/ember`, and
writes chunked Parquet files (`ember2017_raw.parquet`, `ember2018_raw.parquet`)
with low memory overhead.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import tarfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq
from tqdm import tqdm

# Allow importing PEFeatureExtractor from cloned elastic/ember repo
SRC_ROOT = Path(__file__).resolve().parents[1]
EMBER_REPO = SRC_ROOT / "external" / "ember"
if str(EMBER_REPO) not in sys.path:
    sys.path.insert(0, str(EMBER_REPO))

from ember.features import PEFeatureExtractor  # noqa: E402

NUM_FEATURES = 2381
FEATURE_COLS = [f"feature_{i:04d}" for i in range(NUM_FEATURES)]


def build_schema() -> pa.Schema:
    """Return PyArrow schema matching DT081 data_loader expectations."""
    fields = [
        pa.field("sha256", pa.string()),
        pa.field("appeared", pa.string()),
        pa.field("label", pa.int8()),
        pa.field("avclass", pa.string()),
        pa.field("split", pa.string()),
    ]
    fields.extend(pa.field(col, pa.float32()) for col in FEATURE_COLS)
    return pa.schema(fields)


def extract_archive(archive_path: Path, extract_dir: Path) -> Path:
    """Extract .tar.bz2 archive if JSONL files are not already present."""
    existing_jsonl = list(extract_dir.rglob("*.jsonl")) if extract_dir.exists() else []
    if existing_jsonl:
        return extract_dir
    extract_dir.mkdir(parents=True, exist_ok=True)
    print(f"Extracting {archive_path.name} -> {extract_dir} ...")
    with tarfile.open(archive_path, "r:bz2") as tar:
        tar.extractall(path=extract_dir)
    return extract_dir


def _flush_chunk(
    writer: pq.ParquetWriter,
    schema: pa.Schema,
    meta_rows: list[tuple[str, str, int, str | None, str]],
    feat_rows: list[np.ndarray],
) -> None:
    """Convert accumulated rows into a PyArrow RecordBatch and write to Parquet."""
    if not meta_rows:
        return
    sha256_col = pa.array([r[0] for r in meta_rows], type=pa.string())
    appeared_col = pa.array([r[1] for r in meta_rows], type=pa.string())
    label_col = pa.array([r[2] for r in meta_rows], type=pa.int8())
    avclass_col = pa.array([r[3] for r in meta_rows], type=pa.string())
    split_col = pa.array([r[4] for r in meta_rows], type=pa.string())

    feat_mat = np.vstack(feat_rows).astype(np.float32, copy=False)
    feat_arrays = [pa.array(feat_mat[:, i], type=pa.float32()) for i in range(NUM_FEATURES)]

    batch = pa.RecordBatch.from_arrays(
        [sha256_col, appeared_col, label_col, avclass_col, split_col, *feat_arrays],
        schema=schema,
    )
    writer.write_batch(batch)


_WORKER_EXTRACTOR: PEFeatureExtractor | None = None


def _init_worker() -> None:
    global _WORKER_EXTRACTOR
    _WORKER_EXTRACTOR = PEFeatureExtractor(feature_version=2)


def _process_line(args: tuple[str, str]) -> tuple[tuple[str, str, int, str | None, str], np.ndarray]:
    line, split_name = args
    assert _WORKER_EXTRACTOR is not None
    raw = json.loads(line)
    vec = np.asarray(_WORKER_EXTRACTOR.process_raw_features(raw), dtype=np.float32)
    vec = np.nan_to_num(vec, nan=0.0, posinf=0.0, neginf=0.0)
    avc = raw.get("avclass") or None
    meta = (
        str(raw["sha256"]),
        str(raw.get("appeared", "")),
        int(raw["label"]),
        str(avc) if avc else None,
        split_name,
    )
    return meta, vec


def vectorize_jsonl_dir(
    jsonl_dir: Path,
    output_parquet: Path,
    chunk_size: int = 20_000,
    limit: int | None = None,
    workers: int = 1,
) -> int:
    """Vectorize all train/test JSONL files under `jsonl_dir` into `output_parquet`."""
    train_files = sorted(jsonl_dir.rglob("train_features_*.jsonl"))
    test_files = sorted(jsonl_dir.rglob("test_features.jsonl"))
    all_files = [(p, "train") for p in train_files] + [(p, "test") for p in test_files]
    if not all_files:
        raise FileNotFoundError(f"No EMBER JSONL files found under {jsonl_dir}")

    output_parquet.parent.mkdir(parents=True, exist_ok=True)
    schema = build_schema()

    total_written = 0
    meta_buf: list[tuple[str, str, int, str | None, str]] = []
    feat_buf: list[np.ndarray] = []

    def _iter_lines():
        count = 0
        for jsonl_path, split_name in all_files:
            with jsonl_path.open("r", encoding="utf-8") as fin:
                for line in fin:
                    if limit is not None and count >= limit:
                        return
                    count += 1
                    yield (line, split_name)

    with pq.ParquetWriter(output_parquet, schema, compression="snappy") as writer:
        if workers <= 1:
            _init_worker()
            results_iter = (_process_line(item) for item in _iter_lines())
            for meta, vec in tqdm(results_iter, desc=output_parquet.name, unit="samples"):
                meta_buf.append(meta)
                feat_buf.append(vec)
                total_written += 1
                if len(meta_buf) >= chunk_size:
                    _flush_chunk(writer, schema, meta_buf, feat_buf)
                    meta_buf.clear()
                    feat_buf.clear()
        else:
            with ProcessPoolExecutor(max_workers=workers, initializer=_init_worker) as pool:
                results_iter = pool.map(_process_line, _iter_lines(), chunksize=250)
                for meta, vec in tqdm(results_iter, desc=output_parquet.name, unit="samples"):
                    meta_buf.append(meta)
                    feat_buf.append(vec)
                    total_written += 1
                    if len(meta_buf) >= chunk_size:
                        _flush_chunk(writer, schema, meta_buf, feat_buf)
                        meta_buf.clear()
                        feat_buf.clear()

        if meta_buf:
            _flush_chunk(writer, schema, meta_buf, feat_buf)
            meta_buf.clear()
            feat_buf.clear()

    return total_written


def main() -> None:
    parser = argparse.ArgumentParser(description="Extract and vectorize EMBER JSONLs to Parquet")
    parser.add_argument("--data_dir", type=Path, default=Path("data"))
    parser.add_argument("--datasets", nargs="+", default=["ember2017_2", "ember2018"])
    parser.add_argument("--chunk_size", type=int, default=20_000)
    parser.add_argument("--workers", type=int, default=max(1, min(8, (os.cpu_count() or 4) // 2)))
    parser.add_argument("--limit", type=int, default=None, help="Optional row cap for testing")
    args = parser.parse_args()

    archive_map = {
        "ember2017_2": "ember_dataset_2017_2.tar.bz2",
        "ember2018": "ember_dataset_2018_2.tar.bz2",
    }

    for ds in args.datasets:
        if ds not in archive_map:
            raise ValueError(f"Unknown dataset {ds}")
        archive_path = args.data_dir / "raw_archives" / archive_map[ds]
        extract_dir = args.data_dir / "raw_extracted" / ds
        if archive_path.exists():
            extract_archive(archive_path, extract_dir)
        elif not extract_dir.exists():
            raise FileNotFoundError(f"Missing both {archive_path} and {extract_dir}")

        out_name = "ember2017_raw.parquet" if ds == "ember2017_2" else "ember2018_raw.parquet"
        out_parquet = args.data_dir / ds / out_name
        count = vectorize_jsonl_dir(
            extract_dir,
            out_parquet,
            chunk_size=args.chunk_size,
            limit=args.limit,
            workers=args.workers,
        )
        print(f"Wrote {count:,} rows -> {out_parquet}")


if __name__ == "__main__":
    main()
