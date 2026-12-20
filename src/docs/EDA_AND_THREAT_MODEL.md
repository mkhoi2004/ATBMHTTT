# EDA & Threat Model — DT081 (EMBER Temporal Drift)

## 1. Exploratory Data Analysis (EDA) Plan & Checklist
- **Data Source:** EMBER 2017v2 & EMBER 2018 (`https://github.com/elastic/ember`), 2,381 static PE features (`feature_0000`..`feature_2380`).
- **Provenance & Integrity:** Recorded in `results/manifest/data_manifest.json` (SHA256 checksums, file sizes, row counts, `appeared` min/max, NaN/Inf counts).
- **Quality & Leakage Controls (`scripts/data_cleaning.py` & `common/data_loader.py`):**
  1. Remove unlabeled samples (`label == -1`).
  2. Deduplicate `sha256` within each split and across EMBER 2017 / EMBER 2018.
  3. Enforce strict chronological ordering: train & calibration strictly precede 2018 monthly test splits (`assert_no_leakage`).
  4. Verify zero `NaN` / `Inf` values across all 2,381 features.

## 2. Threat Model
- **Assets:** Trained PE malware classifier, calibration layer, feature drift monitor, and evaluation pipeline.
- **Trust Boundaries:**
  - *Data Ingestion Boundary:* Untrusted or corrupted feature tables (missing columns, `NaN`/`Inf`, unlabeled `-1` rows, duplicate hashes causing train-test leakage). Mitigated by `DatasetSplit.__post_init__` and `assert_no_leakage` (verified via `tests/test_data_loader_and_negative.py`).
  - *Execution Environment:* Offline experiments run strictly on public EMBER feature vectors in an isolated local/VM environment; no live malware binaries are executed or scanned against external targets.
- **Key Risks & Mitigations:**
  1. **Temporal Concept Drift:** Malware families and packing/obfuscation evolve over months, degrading static classifiers. Mitigated by monthly temporal evaluation (`AUT`), PSI/KS + SHAP drift reporting, and DDM drift-triggered retraining.
  2. **Train-Test Leakage:** Overlapping `sha256` or future samples in training inflate metrics. Mitigated by strict `appeared` filtering and hash deduplication.
  3. **Miscalibrated Probabilities:** Raw tree scores may not reflect true posterior risk at low FPR thresholds. Mitigated by held-out chronological calibration (`CalibratedClassifierCV`) evaluated via `Brier` and `ECE`.
  4. **Class Imbalance & Asymmetric Error Cost:** Evaluated with `AUC`, `TPR@1%FPR`, `TPR@0.1%FPR`, `F1`, `MCC`, and family-level `FNR` rather than Accuracy alone.
- **Success Criteria (Pre-training):**
  - Zero train-test `sha256` overlap; all unit/negative/integration tests pass.
  - Multi-seed ($\ge 3$) evaluation reporting `AUC`, `TPR@1%FPR`, `AUT(F1)`, `Brier`/`ECE`, plus `SHAP` and `PSI/KS` drift report.
