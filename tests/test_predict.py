"""Tests for risk_data.predict (written before the implementation)."""

import json

import joblib
import numpy as np
import pandas as pd
import pytest

from risk_data import modeling, predict

FEATURES = ["Industry_Sector", "Revenue", "Net_Income"]


@pytest.fixture
def artifacts(tmp_path, monkeypatch):
    """Fit a tiny pipeline, save it like train_final will, and point predict at it."""
    rng = np.random.default_rng(0)
    n = 300
    label = (rng.random(n) < 0.2).astype(int)
    X = pd.DataFrame(
        {
            "Industry_Sector": rng.choice(["Tech", "Energy", "Retail"], n),
            "Revenue": rng.normal(100, 10, n) - label * 15,
            "Net_Income": rng.normal(10, 3, n) - label * 4,
        }
    )
    model = modeling.build_models(X)["logistic_regression"].fit(X, label)

    model_path = tmp_path / "model.pkl"
    metrics_path = tmp_path / "metrics.json"
    joblib.dump(model, model_path)
    metrics_path.write_text(json.dumps({"threshold": 0.4, "features": FEATURES, "model": "test"}))

    monkeypatch.setattr(predict, "MODEL_PATH", model_path)
    monkeypatch.setattr(predict, "METRICS_PATH", metrics_path)
    predict.load_artifacts.cache_clear()
    yield X
    predict.load_artifacts.cache_clear()


def record(X: pd.DataFrame, i: int = 0) -> dict:
    return X.iloc[i].to_dict()


def test_predict_one_returns_probability_label_and_threshold(artifacts):
    result = predict.predict_one(record(artifacts))

    assert set(result) == {"risk_probability", "risk_label", "threshold"}
    assert 0.0 <= result["risk_probability"] <= 1.0
    assert result["risk_label"] in (0, 1)
    assert result["threshold"] == 0.4


def test_predict_one_label_follows_threshold(artifacts):
    rec = record(artifacts)

    low = predict.predict_one(rec, threshold=0.0)
    high = predict.predict_one(rec, threshold=1.0)

    assert low["risk_label"] == 1
    assert high["risk_label"] == 0
    assert low["threshold"] == 0.0


def test_higher_threshold_never_adds_positive_labels(artifacts):
    low = predict.predict_batch(artifacts, threshold=0.2)["risk_label"].sum()
    high = predict.predict_batch(artifacts, threshold=0.6)["risk_label"].sum()

    assert high <= low


def test_predict_batch_keeps_rows_and_adds_columns(artifacts):
    out = predict.predict_batch(artifacts)

    assert len(out) == len(artifacts)
    assert {"risk_probability", "risk_label"} <= set(out.columns)
    assert set(artifacts.columns) <= set(out.columns)
    assert "risk_probability" not in artifacts.columns  # input is not mutated


def test_predict_batch_passes_extra_columns_through(artifacts):
    df = artifacts.assign(Company_ID=[f"C{i}" for i in range(len(artifacts))])

    out = predict.predict_batch(df)

    assert list(out["Company_ID"]) == list(df["Company_ID"])


def test_missing_columns_raise_value_error_naming_them(artifacts):
    with pytest.raises(ValueError, match="Net_Income"):
        predict.predict_batch(artifacts.drop(columns=["Net_Income"]))


def test_predict_one_missing_field_raises_value_error(artifacts):
    rec = record(artifacts)
    del rec["Revenue"]

    with pytest.raises(ValueError, match="Revenue"):
        predict.predict_one(rec)


def test_empty_batch_raises_value_error(artifacts):
    with pytest.raises(ValueError, match="empty"):
        predict.predict_batch(artifacts.iloc[0:0])


@pytest.mark.parametrize("bad", [-0.1, 1.5])
def test_threshold_outside_unit_interval_raises(artifacts, bad):
    with pytest.raises(ValueError, match="threshold"):
        predict.predict_one(record(artifacts), threshold=bad)


def test_missing_model_file_explains_how_to_regenerate(tmp_path, monkeypatch):
    monkeypatch.setattr(predict, "MODEL_PATH", tmp_path / "nope.pkl")
    monkeypatch.setattr(predict, "METRICS_PATH", tmp_path / "nope.json")
    predict.load_artifacts.cache_clear()

    with pytest.raises(FileNotFoundError, match="train_final"):
        predict.load_artifacts()
    predict.load_artifacts.cache_clear()


def test_default_paths_live_in_models_folder():
    assert predict.MODEL_PATH.name == "model.pkl"
    assert predict.METRICS_PATH.name == "metrics.json"
    assert predict.MODEL_PATH.parent.name == "models"
