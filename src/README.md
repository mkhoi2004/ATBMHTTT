# DT081 — PE Malware Classification on EMBER & Temporal Drift Analysis

Clean, reproducible framework for **DT081**: PE malware classification using **EMBER** (2017v2 & 2018), strict chronological (temporal) splitting, probability calibration, SHAP explainability, PSI/KS feature drift reporting, and DDM drift-triggered retraining.

## Project Structure

- `scripts/prepare_ember.py` — Download official EMBER archives or index existing Parquet files and generate `data_manifest.json` (SHA256 checksums, source, license, timestamp, schema, quality stats).
- `scripts/data_cleaning.py` — Remove unlabeled (`label == -1`), deduplicate `sha256` within and across eras (preventing train-test leakage), verify 2,381 EMBER v2 features.
- `common/data_loader.py` — EMBER-only loader, strict `appeared` temporal split (`2017` train/cal $\rightarrow$ `2018` monthly test), leakage assertions.
- `common/classifiers.py` — Baselines (`lightgbm`, `rf`, `mlp`) and post-hoc calibration (`sigmoid` / `isotonic`).
- `common/metrics.py` — `AUC`, `TPR@1%FPR`, `TPR@0.1%FPR`, `F1`, `MCC`, `FPR`, `FNR`, `Brier`, `ECE`, and `AUT` with bootstrap 95% CI.
- `analysis/drift_report.py` — PSI & KS-test feature drift, SHAP `TreeExplainer` top features, family FNR error analysis, and pure-Python DDM drift detector.
- `experiments/run_experiments.py` — Multi-seed experiment runner saving `config.json`, `raw_results.csv`, `summary_with_ci.json`, `drift_report.csv`, `shap_top_features.csv`, and `error_analysis_family.csv`.
- `tests/` — Unit, negative (leakage, NaN/Inf, unlabeled, missing columns), and end-to-end integration tests.
- `docs/` — `PAPER_REPRODUCTION_DT081.md` (DOI `10.1016/j.cose.2024.104082` reproduction sheet & mapping table) and `EDA_AND_THREAT_MODEL.md`.

## Quick Start

```powershell
# 1. Create virtual environment & install locked dependencies
uv venv --python 3.10 .venv
uv pip install --python .venv\Scripts\python.exe -r requirements.txt

# 2. Run unit, negative, and integration tests
.\.venv\Scripts\python.exe -m pytest -v

# 3. Prepare data manifest (from existing EMBER Parquet or --mode download)
.\.venv\Scripts\python.exe -m scripts.prepare_ember --mode existing --source_dir <EMBER_DATA_DIR> --output_dir results/manifest

# 4. Run smoke test (1 seed, LightGBM)
.\.venv\Scripts\python.exe -m experiments.run_experiments --smoke --data-root <EMBER_DATA_DIR> --output-dir results/smoke

# 5. Run full multi-seed experiments (>= 3 seeds)
.\.venv\Scripts\python.exe -m experiments.run_experiments --data-root <EMBER_DATA_DIR> --output-dir results/full --seeds 42 123 456
```
