"""Evaluation metrics: AUC, TPR at low FPR, F1, MCC, AUT, Brier score, and ECE."""

from __future__ import annotations

from typing import Sequence

import numpy as np
from sklearn.metrics import (
    brier_score_loss,
    confusion_matrix,
    f1_score,
    matthews_corrcoef,
    roc_auc_score,
)


def tpr_at_fpr(y_true: np.ndarray, y_proba: np.ndarray, target_fpr: float = 0.01) -> float:
    """Compute TPR at a fixed target FPR threshold on benign negatives."""
    pos = y_proba[y_true == 1]
    neg = y_proba[y_true == 0]
    if len(pos) == 0 or len(neg) == 0:
        return float("nan")
    threshold = float(np.quantile(neg, 1.0 - target_fpr))
    return float((pos >= threshold).mean())


def expected_calibration_error(y_true: np.ndarray, y_proba: np.ndarray, n_bins: int = 10) -> float:
    """Compute Expected Calibration Error (ECE) using uniform probability bins."""
    if len(y_true) == 0:
        return float("nan")
    bins = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    n = len(y_true)
    for i in range(n_bins):
        lo, hi = bins[i], bins[i + 1]
        if i == n_bins - 1:
            mask = (y_proba >= lo) & (y_proba <= hi)
        else:
            mask = (y_proba >= lo) & (y_proba < hi)
        count = int(mask.sum())
        if count > 0:
            acc = float(y_true[mask].mean())
            conf = float(y_proba[mask].mean())
            ece += (count / n) * abs(acc - conf)
    return float(ece)


def basic_metrics(
    y_true: np.ndarray,
    y_pred: np.ndarray,
    y_proba: np.ndarray | None = None,
) -> dict[str, float]:
    """Compute classification, operational (TPR@low FPR), and calibration metrics."""
    f1 = float(f1_score(y_true, y_pred, zero_division=0))
    mcc = float(matthews_corrcoef(y_true, y_pred)) if len(np.unique(y_true)) == 2 else 0.0
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
    fpr = float(fp / (fp + tn)) if (fp + tn) > 0 else 0.0
    fnr = float(fn / (fn + tp)) if (fn + tp) > 0 else 0.0
    out: dict[str, float] = {
        "f1": f1,
        "mcc": mcc,
        "fpr": fpr,
        "fnr": fnr,
        "tp": float(tp),
        "fp": float(fp),
        "tn": float(tn),
        "fn": float(fn),
    }
    if y_proba is not None and len(np.unique(y_true)) == 2:
        out["auc"] = float(roc_auc_score(y_true, y_proba))
        out["tpr_at_1fpr"] = tpr_at_fpr(y_true, y_proba, target_fpr=0.01)
        out["tpr_at_01fpr"] = tpr_at_fpr(y_true, y_proba, target_fpr=0.001)
        out["brier"] = float(brier_score_loss(y_true, y_proba))
        out["ece"] = expected_calibration_error(y_true, y_proba, n_bins=10)
    return out


def aut(values: Sequence[float]) -> float:
    """Area Under Time (Pendlebury et al., USENIX Security 2019), normalized to [0, 1]."""
    arr = np.asarray(values, dtype=np.float64)
    if arr.ndim != 1:
        raise ValueError(f"aut expects 1-D sequence; got shape {arr.shape}")
    if arr.size < 2:
        raise ValueError(f"aut requires >= 2 points; got {arr.size}")
    return float((arr[:-1] + arr[1:]).sum() / (2.0 * (arr.size - 1)))


def aut_with_bootstrap(
    per_seed_curves: np.ndarray,
    n_bootstrap: int = 5_000,
    ci: float = 0.95,
    rng: np.random.Generator | None = None,
) -> dict[str, float]:
    """Compute mean AUT, std, and bootstrap CI across seeds."""
    arr = np.asarray(per_seed_curves, dtype=np.float64)
    if arr.ndim != 2:
        raise ValueError(f"per_seed_curves must be 2-D; got {arr.shape}")
    n_seeds = arr.shape[0]
    per_seed_aut = np.array([aut(arr[i]) for i in range(n_seeds)])
    rng = rng if rng is not None else np.random.default_rng(0)
    boot_means = np.empty(n_bootstrap, dtype=np.float64)
    for b in range(n_bootstrap):
        idx = rng.integers(0, n_seeds, n_seeds)
        boot_means[b] = per_seed_aut[idx].mean()
    alpha = (1.0 - ci) / 2.0
    return {
        "mean": float(per_seed_aut.mean()),
        "std": float(per_seed_aut.std(ddof=1)) if n_seeds > 1 else 0.0,
        "ci_low": float(np.quantile(boot_means, alpha)),
        "ci_high": float(np.quantile(boot_means, 1.0 - alpha)),
    }
