"""Classifier factory and post-hoc probability calibration (Platt / Isotonic)."""

from __future__ import annotations

from typing import Literal

import numpy as np
from imblearn.over_sampling import RandomOverSampler
from imblearn.pipeline import Pipeline as ImbPipeline
from lightgbm import LGBMClassifier
from sklearn.calibration import CalibratedClassifierCV
from sklearn.ensemble import RandomForestClassifier
from sklearn.frozen import FrozenEstimator
from sklearn.linear_model import LogisticRegression
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

ClassifierName = Literal["lightgbm", "rf", "mlp", "logreg"]
CalibrationMethod = Literal["sigmoid", "isotonic"]


def make_classifier(name: ClassifierName, *, seed: int, n_jobs: int = 4):
    """Build an uncalibrated baseline classifier with deterministic seeding."""
    if name == "lightgbm":
        return LGBMClassifier(
            n_estimators=300,
            num_leaves=64,
            is_unbalance=True,
            random_state=seed,
            n_jobs=n_jobs,
            deterministic=True,
            force_row_wise=True,
            verbose=-1,
        )
    if name == "rf":
        return RandomForestClassifier(
            n_estimators=150,
            max_depth=30,
            class_weight="balanced",
            random_state=seed,
            n_jobs=n_jobs,
        )
    if name == "mlp":
        return ImbPipeline([
            ("scaler", StandardScaler()),
            ("oversample", RandomOverSampler(random_state=seed)),
            ("mlp", MLPClassifier(
                hidden_layer_sizes=(256, 128),
                activation="relu",
                random_state=seed,
                max_iter=100,
                early_stopping=True,
                validation_fraction=0.1,
            )),
        ])
    if name == "logreg":
        return Pipeline([
            ("scaler", StandardScaler()),
            ("logreg", LogisticRegression(
                C=10.0,
                solver="lbfgs",
                class_weight="balanced",
                max_iter=200,
                tol=1e-3,
                random_state=seed,
            )),
        ])
    raise ValueError(f"Unknown classifier name: {name}")


def calibrate_classifier(
    fitted_clf,
    X_cal: np.ndarray,
    y_cal: np.ndarray,
    method: CalibrationMethod = "sigmoid",
) -> CalibratedClassifierCV:
    """Calibrate a pre-fitted classifier on a chronologically held-out calibration split."""
    if len(np.unique(y_cal)) < 2:
        raise ValueError("Calibration split must contain both classes (0 and 1).")
    cal = CalibratedClassifierCV(FrozenEstimator(fitted_clf), method=method)
    cal.fit(X_cal, y_cal)
    return cal


def predict_proba_malware(clf, X: np.ndarray) -> np.ndarray:
    """Return P(label == 1) for samples in X."""
    proba = clf.predict_proba(X)
    classes = getattr(clf, "classes_", None)
    if classes is None and hasattr(clf, "named_steps"):
        for step_name in ("mlp", "logreg"):
            if step_name in clf.named_steps:
                classes = clf.named_steps[step_name].classes_
                break
    if classes is None:
        raise RuntimeError("Classifier missing classes_ attribute")
    pos_idx = int(np.where(classes == 1)[0][0])
    return proba[:, pos_idx]
