"""Tests for the final training artifact pipeline."""

import json

import joblib
import numpy as np
import pandas as pd
import pytest

from risk_data import train_final

FEATURES = train_final.FEATURES


@pytest.fixture
def frame():
    rng = np.random.default_rng(42)
    n = 180
    y = (rng.random(n) < 0.25).astype(int)
    data = {"Company_ID": [f"C{i}" for i in range(n)], "Date": "2024-01-01"}
    data["Industry_Sector"] = rng.choice(["Tech", "Finance", "Retail"], size=n)
    for name in FEATURES[1:]:
        signal = y * (1.4 if name in {"Net_Income", "Operating_Income"} else 0.2)
        data[name] = rng.normal(size=n) + signal
    for name in train_final.LEAKAGE_COLUMNS:
        data[name] = rng.normal(size=n)
    data["Financial_Risk_Label"] = y
    return pd.DataFrame(data)


def test_reduced_features_match_deployment_contract(frame):
    X, y = train_final.split_final_features(frame)
    assert X.columns.tolist() == FEATURES
    assert y.name == "Financial_Risk_Label"
    assert len(X) == len(y) == len(frame)
    assert not {"Company_ID", "Date", *train_final.LEAKAGE_COLUMNS} & set(X.columns)


def test_reduced_feature_schema_rejects_missing_contract_column(frame):
    with pytest.raises(ValueError, match="GDP_Growth_Rate"):
        train_final.split_final_features(frame.drop(columns="GDP_Growth_Rate"))


def test_validation_selects_threshold_and_test_is_evaluated_once(frame, tmp_path, monkeypatch):
    model_path = tmp_path / "models" / "model.pkl"
    metrics_path = tmp_path / "models" / "metrics.json"
    monkeypatch.setattr(train_final, "MODEL_PATH", model_path)
    monkeypatch.setattr(train_final, "METRICS_PATH", metrics_path)
    monkeypatch.setattr(train_final, "load_model_data", lambda: frame)

    calls = {"threshold": [], "evaluate": []}

    def select_threshold(y_val, probabilities):
        calls["threshold"].append((set(y_val.index), len(probabilities)))
        return 0.42

    def evaluate(model, X_eval, y_eval, threshold):
        calls["evaluate"].append((set(X_eval.index), set(y_eval.index), threshold))
        return {"precision": 0.5, "recall": 0.4, "f1": 0.44, "roc_auc": 0.7, "pr_auc": 0.3}

    monkeypatch.setattr(train_final.m, "select_threshold", select_threshold)
    monkeypatch.setattr(train_final.m, "evaluate", evaluate)

    metrics, y_val, validation_probabilities = train_final.fit_final_model()

    assert len(calls["threshold"]) == len(calls["evaluate"]) == 1
    validation_rows = calls["threshold"][0][0]
    test_rows = calls["evaluate"][0][0]
    assert validation_rows == set(y_val.index)
    assert len(validation_probabilities) == len(y_val)
    assert validation_rows.isdisjoint(test_rows)
    assert calls["evaluate"][0][2] == metrics["threshold"] == 0.42
    assert 0 < metrics["threshold"] < 1

    saved_model = joblib.load(model_path)
    saved_metrics = json.loads(metrics_path.read_text())
    X, _ = train_final.split_final_features(frame)
    assert saved_model.predict_proba(X.iloc[:3]).shape == (3, 2)
    assert len(saved_metrics["features"]) == 14
    assert saved_metrics["features"] == FEATURES
    assert not set(train_final.LEAKAGE_COLUMNS) & set(saved_metrics["features"])
    assert saved_metrics["model"] == train_final.MODEL_NAME
    assert saved_metrics["threshold_selection"] == "validation_max_f1"
    assert saved_metrics["test_metrics"]["f1"] == 0.44
    assert saved_metrics["split_rows"] == {"train": 108, "validation": 36, "test": 36}
    assert metrics == saved_metrics
