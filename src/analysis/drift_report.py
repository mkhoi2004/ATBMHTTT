"""Feature drift (PSI, KS-test), SHAP explainability, DDM drift detector, and error analysis."""

from __future__ import annotations

import numpy as np
import pandas as pd
import shap
from scipy.stats import ks_2samp


def compute_psi(expected: np.ndarray, actual: np.ndarray, bins: int = 10) -> float:
    """Compute Population Stability Index (PSI) between reference and target 1-D arrays."""
    eps = 1e-6
    quantiles = np.linspace(0.0, 1.0, bins + 1)
    edges = np.unique(np.quantile(expected, quantiles))
    if len(edges) < 2:
        return 0.0
    edges[0] = -np.inf
    edges[-1] = np.inf

    exp_counts, _ = np.histogram(expected, bins=edges)
    act_counts, _ = np.histogram(actual, bins=edges)
    exp_pct = np.clip(exp_counts / max(len(expected), 1), eps, 1.0)
    act_pct = np.clip(act_counts / max(len(actual), 1), eps, 1.0)
    return float(np.sum((act_pct - exp_pct) * np.log(act_pct / exp_pct)))


def compute_feature_drift_report(
    X_ref: np.ndarray,
    X_cur: np.ndarray,
    feature_names: list[str],
    top_n: int = 20,
) -> pd.DataFrame:
    """Compute PSI and KS statistic/p-value per feature and return top drifted features."""
    rows = []
    for idx, fname in enumerate(feature_names):
        ref_col = X_ref[:, idx]
        cur_col = X_cur[:, idx]
        psi = compute_psi(ref_col, cur_col, bins=10)
        ks_stat, ks_p = ks_2samp(ref_col, cur_col)
        rows.append({
            "feature": fname,
            "psi": float(psi),
            "ks_stat": float(ks_stat),
            "ks_pvalue": float(ks_p),
            "ref_mean": float(np.mean(ref_col)),
            "cur_mean": float(np.mean(cur_col)),
        })
    df = pd.DataFrame(rows).sort_values("psi", ascending=False).reset_index(drop=True)
    return df.head(top_n)


def compute_shap_summary(
    lgbm_model,
    X_sample: np.ndarray,
    feature_names: list[str],
    top_n: int = 20,
) -> pd.DataFrame:
    """Compute mean(|SHAP|) for a fitted LightGBM model on a sample."""
    explainer = shap.TreeExplainer(lgbm_model)
    shap_vals = explainer.shap_values(X_sample)
    if isinstance(shap_vals, list):
        shap_vals = shap_vals[1]
    mean_abs = np.abs(shap_vals).mean(axis=0)
    df = pd.DataFrame({
        "feature": feature_names,
        "mean_abs_shap": mean_abs.astype(float),
    }).sort_values("mean_abs_shap", ascending=False).reset_index(drop=True)
    return df.head(top_n)


def family_fnr_breakdown(
    y_true: np.ndarray,
    y_pred: np.ndarray,
    families: np.ndarray,
    min_samples: int = 5,
) -> pd.DataFrame:
    """Compute False Negative Rate (FNR) per malware family for error analysis."""
    mal_mask = y_true == 1
    df = pd.DataFrame({
        "family": families[mal_mask],
        "y_pred": y_pred[mal_mask],
    })
    df["is_fn"] = (df["y_pred"] == 0).astype(int)
    grouped = df.groupby("family", dropna=False).agg(
        total_malware=("is_fn", "count"),
        false_negatives=("is_fn", "sum"),
    ).reset_index()
    grouped["fnr"] = grouped["false_negatives"] / grouped["total_malware"]
    grouped = grouped[grouped["total_malware"] >= min_samples]
    return grouped.sort_values(["fnr", "total_malware"], ascending=[False, False]).reset_index(drop=True)


class DDMDriftDetector:
    """Pure-Python Drift Detection Method (Gama et al., 2004) on binary error stream."""

    def __init__(self, min_instances: int = 30, warning_level: float = 2.0, drift_level: float = 3.0) -> None:
        self.min_instances = min_instances
        self.warning_level = warning_level
        self.drift_level = drift_level
        self.reset()

    def reset(self) -> None:
        self.n = 0
        self.p = 0.0
        self.s = 0.0
        self.p_min = np.inf
        self.s_min = np.inf
        self.drift_detected = False
        self.warning_detected = False

    def update(self, error: int) -> bool:
        """Update with 0 (correct) or 1 (error). Returns True if drift is detected."""
        self.n += 1
        self.p = self.p + (error - self.p) / self.n
        self.s = float(np.sqrt(max(self.p * (1.0 - self.p), 0.0) / self.n))
        self.drift_detected = False
        self.warning_detected = False

        if self.n < self.min_instances:
            return False

        if self.p + self.s < self.p_min + self.s_min:
            self.p_min = self.p
            self.s_min = self.s

        if self.p + self.s > self.p_min + self.drift_level * self.s_min:
            self.drift_detected = True
            return True
        if self.p + self.s > self.p_min + self.warning_level * self.s_min:
            self.warning_detected = True
        return False
