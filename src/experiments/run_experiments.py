"""Run DT081 EMBER temporal experiments: Baselines, Calibration, DDM Drift Retraining, and SHAP.

Outputs in <output_dir>:
  - config.json
  - raw_results.csv          (per seed x classifier x calibration x month metrics + timings)
  - summary_with_ci.json     (AUT mean, std, 95% bootstrap CI per condition)
  - drift_report.csv         (top drifted features via PSI & KS-test across months)
  - shap_top_features.csv    (top SHAP features on train vs. last test month)
  - error_analysis_family.csv (FNR breakdown by avclass malware family)
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.calibration import calibration_curve
from sklearn.metrics import roc_auc_score, roc_curve

from analysis.drift_report import (
    DDMDriftDetector,
    compute_feature_drift_report,
    compute_shap_summary,
    family_fnr_breakdown,
)
from common.classifiers import (
    CalibrationMethod,
    ClassifierName,
    calibrate_classifier,
    make_classifier,
    predict_proba_malware,
)
from common.data_loader import (
    FEATURE_COLS,
    DatasetSplit,
    load_ember_temporal_pooled,
)
from common.metrics import aut_with_bootstrap, basic_metrics
from common.seeds import SEEDS


def _subsample(split: DatasetSplit, max_n: int, seed: int) -> DatasetSplit:
    if len(split) <= max_n:
        return split
    rng = np.random.default_rng(seed)
    idx = np.sort(rng.choice(len(split), size=max_n, replace=False))
    return DatasetSplit(name=split.name, df=split.df.iloc[idx].reset_index(drop=True))


def _roc_and_cal_summary(y_true: np.ndarray, y_prob: np.ndarray, w_fp: float = 5.0, w_fn: float = 1.0) -> dict:
    """Compute ROC curve, Youden's J point, Cost-Weighted point (Eq. 13), and calibration curve."""
    fpr, tpr, thresholds = roc_curve(y_true, y_prob)
    auc_val = float(roc_auc_score(y_true, y_prob))
    n_pos = int((y_true == 1).sum())
    n_neg = int((y_true == 0).sum())

    # Youden's J = TPR - FPR
    j_scores = tpr - fpr
    j_idx = int(np.argmax(j_scores))

    # Cost-weighted threshold (Eq. 13: C = w0 * FPR + w1 * FNR)
    fnr = 1.0 - tpr
    costs = w_fp * fpr + w_fn * fnr
    c_idx = int(np.argmin(costs))

    # Downsample ROC curve to <= 250 points for compact storage
    if len(fpr) > 250:
        idx_ds = np.unique(np.linspace(0, len(fpr) - 1, 250, dtype=int))
        fpr_ds, tpr_ds = fpr[idx_ds], tpr[idx_ds]
    else:
        fpr_ds, tpr_ds = fpr, tpr

    prob_true, prob_pred = calibration_curve(y_true, y_prob, n_bins=10, strategy="uniform")

    return {
        "auc": auc_val,
        "fpr": [float(x) for x in fpr_ds],
        "tpr": [float(x) for x in tpr_ds],
        "youden": {
            "threshold": float(thresholds[j_idx]),
            "fpr": float(fpr[j_idx]),
            "tpr": float(tpr[j_idx]),
            "fp": int(round(fpr[j_idx] * n_neg)),
            "tp": int(round(tpr[j_idx] * n_pos)),
        },
        "cost_weighted": {
            "threshold": float(thresholds[c_idx]),
            "fpr": float(fpr[c_idx]),
            "tpr": float(tpr[c_idx]),
            "fp": int(round(fpr[c_idx] * n_neg)),
            "tp": int(round(tpr[c_idx] * n_pos)),
        },
        "calibration": {
            "prob_true": [float(x) for x in prob_true],
            "prob_pred": [float(x) for x in prob_pred],
        },
    }


def run_suite(
    data_root: Path,
    output_dir: Path,
    seeds: list[int],
    classifiers: list[ClassifierName],
    cal_method: CalibrationMethod = "sigmoid",
    max_train_samples: int = 100_000,
    max_month_samples: int = 25_000,
    n_jobs: int = 4,
) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    train_full, cal_full, monthly_full = load_ember_temporal_pooled(
        data_root,
        max_train_pool=max(max_train_samples, 1000),
        max_cal_pool=max(max_month_samples, 500),
        max_month_pool=max(max_month_samples, 500),
        seed=seeds[0],
    )

    config = {
        "data_root": str(data_root),
        "seeds": seeds,
        "classifiers": classifiers,
        "calibration_method": cal_method,
        "max_train_samples": max_train_samples,
        "max_month_samples": max_month_samples,
        "n_jobs": n_jobs,
        "months": [m.name.split("@")[-1] for m in monthly_full],
    }
    (output_dir / "config.json").write_text(json.dumps(config, indent=2), encoding="utf-8")

    records: list[dict] = []
    drift_frames: list[pd.DataFrame] = []
    shap_frames: list[pd.DataFrame] = []
    family_frames: list[pd.DataFrame] = []
    roc_cal_data: dict = {}

    for seed in seeds:
        train_sp = _subsample(train_full, max_train_samples, seed)
        cal_sp = _subsample(cal_full, max_month_samples, seed)
        monthly_sps = [_subsample(m, max_month_samples, seed) for m in monthly_full]

        for clf_name in classifiers:
            t0 = time.perf_counter()
            base_clf = make_classifier(clf_name, seed=seed, n_jobs=n_jobs)
            base_clf.fit(train_sp.X, train_sp.y)
            train_sec = time.perf_counter() - t0

            cal_clf = calibrate_classifier(base_clf, cal_sp.X, cal_sp.y, method=cal_method)

            # Evaluate both uncalibrated baseline and calibrated variant across months
            for variant, model in [("baseline", base_clf), (f"calibrated_{cal_method}", cal_clf)]:
                for m_sp in monthly_sps:
                    month_str = m_sp.name.split("@")[-1]
                    ti = time.perf_counter()
                    proba = predict_proba_malware(model, m_sp.X)
                    infer_ms = (time.perf_counter() - ti) * 1000.0
                    pred = (proba >= 0.5).astype(np.int8)
                    m_dict = basic_metrics(m_sp.y, pred, proba)
                    records.append({
                        "seed": seed,
                        "classifier": clf_name,
                        "variant": variant,
                        "month": month_str,
                        "n_samples": len(m_sp),
                        "train_time_sec": round(train_sec, 3),
                        "infer_ms_per_1k": round(infer_ms / max(len(m_sp) / 1000.0, 1e-6), 3),
                        **m_dict,
                    })
                    if seed == seeds[0] and month_str in {
                        monthly_sps[0].name.split("@")[-1],
                        monthly_sps[-1].name.split("@")[-1],
                    }:
                        roc_cal_data[f"{clf_name}__{variant}__{month_str}"] = _roc_and_cal_summary(m_sp.y, proba)

            # DDM drift-triggered retraining variant for LightGBM
            if clf_name == "lightgbm":
                ddm_clf = make_classifier("lightgbm", seed=seed, n_jobs=n_jobs)
                ddm_clf.fit(train_sp.X, train_sp.y)
                detector = DDMDriftDetector(min_instances=50)
                retrain_count = 0
                cur_X, cur_y = train_sp.X, train_sp.y

                for m_sp in monthly_sps:
                    month_str = m_sp.name.split("@")[-1]
                    ti = time.perf_counter()
                    proba = predict_proba_malware(ddm_clf, m_sp.X)
                    infer_ms = (time.perf_counter() - ti) * 1000.0
                    pred = (proba >= 0.5).astype(np.int8)
                    m_dict = basic_metrics(m_sp.y, pred, proba)

                    errors = (pred != m_sp.y).astype(int)
                    triggered = any(detector.update(int(e)) for e in errors)
                    if triggered:
                        # Update with 5% labeled budget from current month
                        rng = np.random.default_rng(seed)
                        k = max(int(0.05 * len(m_sp)), 100)
                        idx = rng.choice(len(m_sp), size=min(k, len(m_sp)), replace=False)
                        cur_X = np.vstack([cur_X, m_sp.X[idx]])
                        cur_y = np.concatenate([cur_y, m_sp.y[idx]])
                        ddm_clf = make_classifier("lightgbm", seed=seed, n_jobs=n_jobs)
                        ddm_clf.fit(cur_X, cur_y)
                        detector.reset()
                        retrain_count += 1

                    records.append({
                        "seed": seed,
                        "classifier": clf_name,
                        "variant": "ddm_retrain",
                        "month": month_str,
                        "n_samples": len(m_sp),
                        "train_time_sec": round(train_sec, 3),
                        "infer_ms_per_1k": round(infer_ms / max(len(m_sp) / 1000.0, 1e-6), 3),
                        "retrain_count": retrain_count,
                        **m_dict,
                    })

            # On first seed + lightgbm, generate SHAP, PSI/KS drift report, and family error analysis
            if seed == seeds[0] and clf_name == "lightgbm" and monthly_sps:
                rng = np.random.default_rng(seed)
                ref_idx = rng.choice(len(train_sp), size=min(2000, len(train_sp)), replace=False)
                shap_train = compute_shap_summary(base_clf, train_sp.X[ref_idx], FEATURE_COLS, top_n=25)
                shap_train["split"] = "train_2017"
                shap_frames.append(shap_train)

                last_m = monthly_sps[-1]
                cur_idx = rng.choice(len(last_m), size=min(2000, len(last_m)), replace=False)
                shap_last = compute_shap_summary(base_clf, last_m.X[cur_idx], FEATURE_COLS, top_n=25)
                shap_last["split"] = last_m.name
                shap_frames.append(shap_last)

                for m_sp in monthly_sps:
                    m_idx = rng.choice(len(m_sp), size=min(3000, len(m_sp)), replace=False)
                    dr = compute_feature_drift_report(train_sp.X[ref_idx], m_sp.X[m_idx], FEATURE_COLS, top_n=25)
                    dr["month"] = m_sp.name.split("@")[-1]
                    drift_frames.append(dr)

                last_proba = predict_proba_malware(cal_clf, last_m.X)
                last_pred = (last_proba >= 0.5).astype(np.int8)
                fam_df = family_fnr_breakdown(last_m.y, last_pred, last_m.family, min_samples=5)
                fam_df["month"] = last_m.name.split("@")[-1]
                family_frames.append(fam_df)

            pd.DataFrame(records).to_csv(output_dir / "raw_results.csv", index=False)
            print(f"[progress] Finished seed={seed}, clf={clf_name} (train={train_sec:.1f}s)", flush=True)

    res_df = pd.DataFrame(records)
    res_df.to_csv(output_dir / "raw_results.csv", index=False)

    # Aggregate AUT with 95% bootstrap CI
    summary = {}
    for (clf_name, variant), grp in res_df.groupby(["classifier", "variant"]):
        pivot = grp.pivot(index="seed", columns="month", values="f1").dropna(axis=1)
        if pivot.shape[1] >= 2:
            summary[f"{clf_name}__{variant}"] = {
                "aut_f1": aut_with_bootstrap(pivot.to_numpy()),
                "mean_auc": float(grp["auc"].mean()),
                "mean_tpr_at_1fpr": float(grp["tpr_at_1fpr"].mean()),
                "mean_brier": float(grp["brier"].mean()),
                "mean_ece": float(grp["ece"].mean()),
            }
    (output_dir / "summary_with_ci.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    if drift_frames:
        pd.concat(drift_frames, ignore_index=True).to_csv(output_dir / "drift_report.csv", index=False)
    if shap_frames:
        pd.concat(shap_frames, ignore_index=True).to_csv(output_dir / "shap_top_features.csv", index=False)
    if family_frames:
        pd.concat(family_frames, ignore_index=True).to_csv(output_dir / "error_analysis_family.csv", index=False)
    if roc_cal_data:
        (output_dir / "roc_and_calibration.json").write_text(json.dumps(roc_cal_data, indent=2), encoding="utf-8")

    print(f"Experiments complete. Artifacts saved to {output_dir}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Run DT081 EMBER temporal experiments")
    parser.add_argument("--data-root", type=Path, default=Path("data"))
    parser.add_argument("--output-dir", type=Path, default=Path("results"))
    parser.add_argument("--seeds", type=int, nargs="+", default=SEEDS[:3])
    parser.add_argument("--classifiers", nargs="+", default=["lightgbm", "rf"])
    parser.add_argument("--cal-method", choices=["sigmoid", "isotonic"], default="sigmoid")
    parser.add_argument("--smoke", action="store_true", help="Fast smoke run with small sample limits")
    parser.add_argument("--n-jobs", type=int, default=4)
    args = parser.parse_args()

    max_train = 6_000 if args.smoke else 100_000
    max_month = 2_000 if args.smoke else 25_000
    seeds = [args.seeds[0]] if args.smoke else args.seeds
    clfs = ["lightgbm"] if args.smoke else args.classifiers

    run_suite(
        data_root=args.data_root,
        output_dir=args.output_dir,
        seeds=seeds,
        classifiers=clfs,
        cal_method=args.cal_method,
        max_train_samples=max_train,
        max_month_samples=max_month,
        n_jobs=args.n_jobs,
    )


if __name__ == "__main__":
    main()
