"""Unit tests for evaluation, calibration, and AUT metrics."""

import numpy as np
import pytest

from common.metrics import (
    aut,
    aut_with_bootstrap,
    basic_metrics,
    expected_calibration_error,
    tpr_at_fpr,
)


def test_tpr_at_fpr_perfect_separation() -> None:
    y_true = np.array([0] * 100 + [1] * 100)
    y_proba = np.concatenate([np.linspace(0.0, 0.3, 100), np.linspace(0.7, 1.0, 100)])
    assert tpr_at_fpr(y_true, y_proba, target_fpr=0.01) == pytest.approx(1.0)


def test_ece_perfect_calibration_is_near_zero() -> None:
    y_true = np.array([0, 0, 0, 0, 1, 1, 1, 1])
    y_proba = np.array([0.05, 0.05, 0.05, 0.05, 0.95, 0.95, 0.95, 0.95])
    assert expected_calibration_error(y_true, y_proba, n_bins=10) == pytest.approx(0.05)


def test_basic_metrics_contains_operational_and_calibration_keys() -> None:
    y_true = np.array([0, 0, 1, 1, 0, 1])
    y_pred = np.array([0, 0, 1, 1, 0, 1])
    y_proba = np.array([0.1, 0.2, 0.8, 0.9, 0.15, 0.85])
    m = basic_metrics(y_true, y_pred, y_proba)
    for key in ("f1", "mcc", "fpr", "fnr", "auc", "tpr_at_1fpr", "tpr_at_01fpr", "brier", "ece"):
        assert key in m
    assert m["f1"] == pytest.approx(1.0)
    assert m["auc"] == pytest.approx(1.0)


def test_aut_and_bootstrap_ci() -> None:
    assert aut([1.0, 1.0, 1.0]) == pytest.approx(1.0)
    assert aut([1.0, 0.5, 0.0]) == pytest.approx(0.5)
    curves = np.array([[0.9, 0.85, 0.8], [0.92, 0.86, 0.82], [0.88, 0.84, 0.78]])
    res = aut_with_bootstrap(curves, n_bootstrap=500)
    assert res["ci_low"] <= res["mean"] <= res["ci_high"]
