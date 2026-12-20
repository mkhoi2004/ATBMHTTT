"""End-to-end integration test on a synthetic EMBER-schema corpus."""

import json
from pathlib import Path

import numpy as np
import pandas as pd

from common.data_loader import FEATURE_COLS
from experiments.run_experiments import run_suite
from scripts.prepare_ember import prepare_from_existing


def _synth_ember_parquet(path: Path, year: int, months: list[int], n_per_month: int, seed: int) -> None:
    rng = np.random.default_rng(seed)
    rows = []
    for m in months:
        feats = rng.standard_normal((n_per_month, len(FEATURE_COLS))).astype(np.float32)
        y = np.array([i % 2 for i in range(n_per_month)], dtype=np.int8)
        # Inject separable signal in first 3 features
        feats[y == 1, :3] += 2.0
        df = pd.DataFrame(feats, columns=FEATURE_COLS)
        df.insert(0, "sha256", [f"y{year}_m{m}_{i:04d}" for i in range(n_per_month)])
        df.insert(1, "appeared", [f"{year}-{m:02d}" for _ in range(n_per_month)])
        df.insert(2, "label", y)
        df.insert(3, "avclass", ["trickbot" if lbl == 1 else "" for lbl in y])
        rows.append(df)
    path.parent.mkdir(parents=True, exist_ok=True)
    pd.concat(rows, ignore_index=True).to_parquet(path, index=False)


def test_end_to_end_pipeline_with_manifest_calibration_shap_and_drift(tmp_path: Path) -> None:
    data_root = tmp_path / "data"
    out_dir = tmp_path / "results"
    _synth_ember_parquet(data_root / "ember2017_2" / "ember2017_cleaned.parquet", 2017, [1, 6, 11, 12], 30, seed=1)
    _synth_ember_parquet(data_root / "ember2018" / "ember2018_cleaned.parquet", 2018, [1, 2, 3], 30, seed=2)

    manifest = prepare_from_existing(data_root, data_root, copy_files=False)
    assert len(manifest["files"]) == 2
    assert (data_root / "data_manifest.json").exists()

    run_suite(
        data_root=data_root,
        output_dir=out_dir,
        seeds=[42, 123, 456],
        classifiers=["lightgbm"],
        cal_method="sigmoid",
        max_train_samples=100,
        max_month_samples=50,
        n_jobs=1,
    )

    for fname in (
        "config.json",
        "raw_results.csv",
        "summary_with_ci.json",
        "drift_report.csv",
        "shap_top_features.csv",
        "error_analysis_family.csv",
    ):
        assert (out_dir / fname).exists(), f"Missing artifact: {fname}"

    summary = json.loads((out_dir / "summary_with_ci.json").read_text(encoding="utf-8"))
    assert "lightgbm__baseline" in summary
    assert "lightgbm__calibrated_sigmoid" in summary
    assert "lightgbm__ddm_retrain" in summary
