"""Unit and negative tests for data loading, cleaning, leakage checks, and classifiers."""

import numpy as np
import pandas as pd
import pytest

from common.classifiers import calibrate_classifier, make_classifier
from common.data_loader import FEATURE_COLS, DatasetSplit, assert_no_leakage
from scripts.data_cleaning import clean_ember_datasets


def _make_df(n: int = 20, year: int = 2017, month: int = 1, seed: int = 0, prefix: str = "h") -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    feats = rng.standard_normal((n, len(FEATURE_COLS))).astype(np.float32)
    df = pd.DataFrame(feats, columns=FEATURE_COLS)
    df.insert(0, "sha256", [f"{prefix}_{i:04d}" for i in range(n)])
    df.insert(1, "timestamp", pd.to_datetime([f"{year}-{month:02d}-15"] * n))
    df.insert(2, "label", np.array([i % 2 for i in range(n)], dtype=np.int8))
    df.insert(3, "family", ["emotet" if i % 2 == 1 else None for i in range(n)])
    return df


def test_clean_removes_unlabeled_and_cross_era_duplicates() -> None:
    df17 = _make_df(10, year=2017, prefix="shared")
    df17.loc[0, "label"] = -1  # unlabeled
    df18 = _make_df(10, year=2018, prefix="shared")  # overlaps sha256 with df17
    cleaned, report = clean_ember_datasets({"ember2017": df17, "ember2018": df18})
    assert len(cleaned["ember2017"]) == 9
    assert report["steps"]["ember2017"]["unlabeled_removed"] == 1
    assert report["steps"]["ember2018"]["cross_split_duplicates_removed"] == 9
    assert len(cleaned["ember2018"]) == 1  # only shared_0000 which was dropped from 2017


# --- Negative tests (malformed data, leakage, invalid inputs) ---

def test_negative_missing_columns_raises() -> None:
    df = _make_df(5).drop(columns=["feature_0000"])
    with pytest.raises(ValueError, match="missing columns"):
        DatasetSplit("bad_cols", df)


def test_negative_unlabeled_samples_rejected() -> None:
    df = _make_df(5)
    df.loc[2, "label"] = -1
    with pytest.raises(ValueError, match="unlabeled"):
        DatasetSplit("bad_label", df)


def test_negative_nan_or_inf_rejected() -> None:
    df_nan = _make_df(5)
    df_nan.loc[0, "feature_0010"] = np.nan
    with pytest.raises(ValueError, match="NaN or Inf"):
        DatasetSplit("bad_nan", df_nan)

    df_inf = _make_df(5)
    df_inf.loc[1, "feature_0020"] = np.inf
    with pytest.raises(ValueError, match="NaN or Inf"):
        DatasetSplit("bad_inf", df_inf)


def test_negative_train_test_leakage_detected() -> None:
    sp1 = DatasetSplit("train", _make_df(5, prefix="dup"))
    sp2 = DatasetSplit("test", _make_df(5, year=2018, prefix="dup"))
    with pytest.raises(ValueError, match="leakage detected"):
        assert_no_leakage(sp1, sp2)


def test_negative_calibration_single_class_rejected() -> None:
    rng = np.random.default_rng(42)
    X_tr = rng.standard_normal((20, 10)).astype(np.float32)
    y_tr = np.array([0, 1] * 10, dtype=np.int8)
    clf = make_classifier("lightgbm", seed=42, n_jobs=1)
    clf.fit(X_tr, y_tr)
    with pytest.raises(ValueError, match="both classes"):
        calibrate_classifier(clf, X_tr[:5], np.zeros(5, dtype=np.int8))


def test_negative_unknown_classifier_rejected() -> None:
    with pytest.raises(ValueError, match="Unknown classifier"):
        make_classifier("unknown_model", seed=42)  # type: ignore[arg-type]
