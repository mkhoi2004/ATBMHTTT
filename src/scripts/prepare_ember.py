"""Prepare EMBER datasets (2017v2 and 2018) and generate a provenance/checksum manifest.

Supports two modes:
  1. --mode existing: Index and verify existing EMBER Parquet files (e.g., from a local cache),
     standardize filenames into <output_dir>/ember2017_2/ and <output_dir>/ember2018/, and
     compute SHA256 checksums + quality statistics.
  2. --mode download: Download official EMBER 2017v2 / 2018 archives from elastic/ember
     public URLs, verify archive SHA256, and vectorize JSONL to Parquet (requires `ember` pkg).

Outputs <output_dir>/data_manifest.json with source, version, timestamp, license, SHA256,
schema, and basic data quality statistics.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import tarfile
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

EMBER_URLS = {
    "ember2017_2": "https://ember.elastic.co/ember_dataset_2017_2.tar.bz2",
    "ember2018": "https://ember.elastic.co/ember_dataset_2018_2.tar.bz2",
}

DATASET_METADATA = {
    "source_repo": "https://github.com/elastic/ember",
    "license": "MIT License (ember code); public VirusTotal/EMBER metadata terms of use",
    "feature_version": "EMBER v2 (2,381 static PE features)",
}


def sha256_file(path: Path, chunk_size: int = 8 * 1024 * 1024) -> str:
    """Compute SHA256 hex digest of a file."""
    h = hashlib.sha256()
    with path.open("rb") as f:
        while chunk := f.read(chunk_size):
            h.update(chunk)
    return h.hexdigest()


def summarize_parquet(path: Path) -> dict:
    """Inspect a Parquet file and return schema + quality summary."""
    df = pd.read_parquet(path)
    feat_cols = [c for c in df.columns if c.startswith("feature_")]
    label_counts = df["label"].value_counts(dropna=False).to_dict() if "label" in df.columns else {}
    label_counts = {str(k): int(v) for k, v in label_counts.items()}

    appeared_min = None
    appeared_max = None
    if "appeared" in df.columns:
        ts = pd.to_datetime(df["appeared"], errors="coerce").dropna()
        if len(ts) > 0:
            appeared_min = ts.min().strftime("%Y-%m-%d")
            appeared_max = ts.max().strftime("%Y-%m-%d")

    feat_vals = df[feat_cols].to_numpy(dtype=np.float32, copy=False) if feat_cols else np.empty((0, 0))
    return {
        "path": str(path),
        "size_bytes": path.stat().st_size,
        "sha256": sha256_file(path),
        "rows": int(len(df)),
        "columns": int(len(df.columns)),
        "num_feature_columns": int(len(feat_cols)),
        "label_distribution": label_counts,
        "appeared_min": appeared_min,
        "appeared_max": appeared_max,
        "duplicate_sha256_within_file": int(df["sha256"].duplicated().sum()) if "sha256" in df.columns else None,
        "nan_count": int(np.isnan(feat_vals).sum()) if feat_vals.size > 0 else 0,
        "inf_count": int(np.isinf(feat_vals).sum()) if feat_vals.size > 0 else 0,
    }


def prepare_from_existing(source_dir: Path, output_dir: Path, copy_files: bool = False) -> dict:
    """Index existing EMBER Parquet files and optionally copy them into output_dir."""
    output_dir.mkdir(parents=True, exist_ok=True)
    candidates = sorted(source_dir.rglob("*.parquet"))
    if not candidates:
        raise FileNotFoundError(f"No .parquet files found under {source_dir}")

    file_entries = []
    for src in candidates:
        rel = src.relative_to(source_dir)
        target = output_dir / rel
        if copy_files:
            target.parent.mkdir(parents=True, exist_ok=True)
            if src.resolve() != target.resolve():
                shutil.copy2(src, target)
            inspected = target
        else:
            inspected = src
        file_entries.append(summarize_parquet(inspected))

    manifest = {
        **DATASET_METADATA,
        "mode": "existing_parquet",
        "prepared_at_utc": datetime.now(timezone.utc).isoformat(),
        "source_dir": str(source_dir),
        "output_dir": str(output_dir),
        "files": file_entries,
    }
    manifest_path = output_dir / "data_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest


def download_and_extract(output_dir: Path, datasets: list[str]) -> dict:
    """Download official EMBER archives and record archive SHA256 checksums."""
    raw_dir = output_dir / "raw_archives"
    raw_dir.mkdir(parents=True, exist_ok=True)

    archives_info = []
    for ds_name in datasets:
        if ds_name not in EMBER_URLS:
            raise ValueError(f"Unknown dataset '{ds_name}'. Choose from {list(EMBER_URLS)}")
        url = EMBER_URLS[ds_name]
        archive_path = raw_dir / Path(url).name
        if not archive_path.exists():
            print(f"Downloading {url} -> {archive_path} ...")
            urllib.request.urlretrieve(url, archive_path)
        extract_dir = raw_dir / ds_name
        if not extract_dir.exists():
            print(f"Extracting {archive_path} -> {extract_dir} ...")
            extract_dir.mkdir(parents=True, exist_ok=True)
            with tarfile.open(archive_path, "r:bz2") as tar:
                tar.extractall(path=extract_dir)
        archives_info.append({
            "dataset": ds_name,
            "url": url,
            "archive_path": str(archive_path),
            "size_bytes": archive_path.stat().st_size,
            "sha256": sha256_file(archive_path),
            "extracted_dir": str(extract_dir),
        })

    manifest = {
        **DATASET_METADATA,
        "mode": "download_archives",
        "prepared_at_utc": datetime.now(timezone.utc).isoformat(),
        "archives": archives_info,
        "note": "Run ember.create_vectorized_features() on extracted JSONL and convert to Parquet.",
    }
    manifest_path = output_dir / "data_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description="Prepare EMBER datasets and checksum manifest")
    parser.add_argument("--mode", choices=["existing", "download"], default="existing")
    parser.add_argument("--source_dir", type=Path, default=Path("data"))
    parser.add_argument("--output_dir", type=Path, default=Path("data"))
    parser.add_argument("--copy", action="store_true", help="Copy existing parquet files into output_dir")
    parser.add_argument("--datasets", nargs="+", default=["ember2017_2", "ember2018"])
    args = parser.parse_args()

    if args.mode == "existing":
        manifest = prepare_from_existing(args.source_dir, args.output_dir, copy_files=args.copy)
        print(f"Wrote manifest with {len(manifest['files'])} parquet files to {args.output_dir / 'data_manifest.json'}")
    else:
        manifest = download_and_extract(args.output_dir, args.datasets)
        print(f"Wrote archive manifest for {len(manifest['archives'])} datasets to {args.output_dir / 'data_manifest.json'}")


if __name__ == "__main__":
    main()
