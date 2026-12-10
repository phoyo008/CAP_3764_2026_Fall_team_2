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


def test_final_fit_selects_threshold_from_training_oof_and_evaluates_test_once(
    frame, tmp_path, monkeypatch
):
    model_path = tmp_path / "models" / "model.pkl"
    metrics_path = tmp_path / "models" / "metrics.json"
    monkeypatch.setattr(train_final, "MODEL_PATH", model_path)
    monkeypatch.setattr(train_final, "METRICS_PATH", metrics_path)
    monkeypatch.setattr(train_final, "load_model_data", lambda: frame)

    calls = {"threshold": [], "evaluate": [], "cv": []}

    def select_threshold(y_oof, proba_oof):
        calls["threshold"].append((set(y_oof.index), len(proba_oof)))
        return 0.42

    def cross_val_predict(model, X_train, y_train, cv, method):
        calls["cv"].append((set(X_train.index), set(y_train.index), method, cv))
        return np.column_stack([np.full(len(y_train), 0.6), np.full(len(y_train), 0.4)])

    def evaluate(model, X_eval, y_eval, threshold):
        calls["evaluate"].append((set(X_eval.index), set(y_eval.index), threshold))
        return {"precision": 0.5, "recall": 0.4, "f1": 0.44, "roc_auc": 0.7, "pr_auc": 0.3}

    monkeypatch.setattr(train_final.m, "select_threshold", select_threshold)
    monkeypatch.setattr(train_final.m, "evaluate", evaluate)
    monkeypatch.setattr(train_final, "cross_val_predict", cross_val_predict)

    metrics, y_oof, probabilities_oof = train_final.fit_final_model()

    assert len(calls["threshold"]) == 1
    assert len(calls["evaluate"]) == 1
    oof_rows = calls["threshold"][0][0]
    train_rows = calls["cv"][0][0]
    test_rows = calls["evaluate"][0][0]
    assert oof_rows == train_rows == calls["cv"][0][1]
    assert set(y_oof.index) == oof_rows
    assert len(probabilities_oof) == len(y_oof)
    assert calls["cv"][0][2] == "predict_proba"
    assert oof_rows.isdisjoint(test_rows)
    assert calls["evaluate"][0][2] == metrics["threshold"] == 0.42
    assert 0 < metrics["threshold"] < 1

    saved_model = joblib.load(model_path)
    saved_metrics = json.loads(metrics_path.read_text())
    probabilities = saved_model.predict_proba(
        train_final.split_final_features(frame)[0].iloc[:3]
    )
    assert probabilities.shape == (3, 2)
    assert len(saved_metrics["features"]) == 14
    assert saved_metrics["features"] == FEATURES
    assert not set(train_final.LEAKAGE_COLUMNS) & set(saved_metrics["features"])
    assert saved_metrics["model"] == train_final.MODEL_NAME
    assert saved_metrics["test_metrics"]["f1"] == 0.44
    assert metrics == saved_metrics
