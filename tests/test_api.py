"""Tests for the FastAPI service (risk_api.main), written before the implementation.

A tiny pipeline is fitted on synthetic data with the 14 contract features, so the tests do not
need the real models/model.pkl. The API is exercised through FastAPI's TestClient.
"""

import json

import joblib
import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient

from risk_api.main import app
from risk_data import modeling, predict

# Reduced feature set from docs/DEPLOYMENT_CONTRACT.md (14 columns, no leakage columns).
NUMERIC_FEATURES = [
    "Total_Assets", "Current_Assets", "Current_Liabilities",
    "Net_Income", "Revenue", "Operating_Income",
    "Return_on_Assets", "Working_Capital_Ratio",
    "Stock_Price_Close", "Volatility_Index",
    "GDP_Growth_Rate", "Interest_Rate", "Inflation_Rate",
]
FEATURES = ["Industry_Sector", *NUMERIC_FEATURES]
THRESHOLD = 0.4


@pytest.fixture
def stub_data():
    """Synthetic companies with a weak signal so the stub model gives varied probabilities."""
    rng = np.random.default_rng(0)
    n = 200
    label = (rng.random(n) < 0.2).astype(int)
    X = pd.DataFrame({name: rng.normal(100, 10, n) for name in NUMERIC_FEATURES})
    X["Net_Income"] -= label * 15
    X.insert(0, "Industry_Sector", rng.choice(["Energy", "Finance", "Retail"], n))
    return X, label


@pytest.fixture
def client(stub_data, tmp_path, monkeypatch):
    """Save a stub artifact like train_final will, point predict at it, and return a client."""
    X, label = stub_data
    model = modeling.build_models(X)["logistic_regression"].fit(X, label)
    joblib.dump(model, tmp_path / "model.pkl")
    (tmp_path / "metrics.json").write_text(
        json.dumps({"threshold": THRESHOLD, "features": FEATURES, "model": "stub"})
    )
    monkeypatch.setattr(predict, "MODEL_PATH", tmp_path / "model.pkl")
    monkeypatch.setattr(predict, "METRICS_PATH", tmp_path / "metrics.json")
    predict.load_artifacts.cache_clear()
    yield TestClient(app)
    predict.load_artifacts.cache_clear()


@pytest.fixture
def no_model_client(tmp_path, monkeypatch):
    """Client whose model files do not exist."""
    monkeypatch.setattr(predict, "MODEL_PATH", tmp_path / "missing.pkl")
    monkeypatch.setattr(predict, "METRICS_PATH", tmp_path / "missing.json")
    predict.load_artifacts.cache_clear()
    yield TestClient(app)
    predict.load_artifacts.cache_clear()


def payload(X: pd.DataFrame, i: int = 0) -> dict:
    """One company as JSON-ready plain Python values."""
    return json.loads(X.iloc[[i]].to_json(orient="records"))[0]


def csv_upload(df: pd.DataFrame) -> dict:
    return {"file": ("batch.csv", df.to_csv(index=False).encode(), "text/csv")}


# /health ---------------------------------------------------------------------------------


def test_health_reports_model_loaded_and_threshold(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "model_loaded": True, "threshold": THRESHOLD}


def test_health_returns_503_when_model_files_missing(no_model_client):
    response = no_model_client.get("/health")

    assert response.status_code == 503
    assert "train_final" in response.json()["detail"]


# /predict --------------------------------------------------------------------------------


def test_predict_valid_payload(client, stub_data):
    X, _ = stub_data
    response = client.post("/predict", json=payload(X))

    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"risk_probability", "risk_label", "threshold"}
    assert 0.0 <= body["risk_probability"] <= 1.0
    assert body["risk_label"] == int(body["risk_probability"] >= THRESHOLD)
    assert body["threshold"] == THRESHOLD


def test_predict_matches_predict_module(client, stub_data):
    X, _ = stub_data
    record = payload(X, 3)

    body = client.post("/predict", json=record).json()

    assert body == pytest.approx(predict.predict_one(record))


def test_predict_threshold_query_overrides_default(client, stub_data):
    X, _ = stub_data
    low = client.post("/predict", params={"threshold": 0.0}, json=payload(X)).json()
    high = client.post("/predict", params={"threshold": 1.0}, json=payload(X)).json()

    assert (low["risk_label"], low["threshold"]) == (1, 0.0)
    assert (high["risk_label"], high["threshold"]) == (0, 1.0)


def test_predict_ignores_extra_fields(client, stub_data):
    X, _ = stub_data
    response = client.post("/predict", json={**payload(X), "Company_ID": "C1"})

    assert response.status_code == 200


def test_predict_missing_field_is_422(client, stub_data):
    X, _ = stub_data
    record = payload(X)
    del record["Revenue"]

    response = client.post("/predict", json=record)

    assert response.status_code == 422
    assert any("Revenue" in item["loc"] for item in response.json()["detail"])


def test_predict_wrong_type_is_422(client, stub_data):
    X, _ = stub_data
    response = client.post("/predict", json={**payload(X), "Total_Assets": "a lot"})

    assert response.status_code == 422


@pytest.mark.parametrize("bad", [-0.1, 1.5])
def test_predict_threshold_out_of_range_is_422(client, stub_data, bad):
    X, _ = stub_data
    response = client.post("/predict", params={"threshold": bad}, json=payload(X))

    assert response.status_code == 422


def test_predict_returns_503_when_model_files_missing(no_model_client, stub_data):
    X, _ = stub_data
    response = no_model_client.post("/predict", json=payload(X))

    assert response.status_code == 503
    assert "train_final" in response.json()["detail"]


# /predict/batch --------------------------------------------------------------------------


def test_batch_valid_csv(client, stub_data):
    X, _ = stub_data
    batch = X.head(25)

    response = client.post("/predict/batch", files=csv_upload(batch))

    assert response.status_code == 200
    body = response.json()
    assert body["n_rows"] == 25
    assert [p["row"] for p in body["predictions"]] == list(range(25))
    assert body["n_at_risk"] == sum(p["risk_label"] for p in body["predictions"])
    for p in body["predictions"]:
        assert 0.0 <= p["risk_probability"] <= 1.0
        assert p["risk_label"] == int(p["risk_probability"] >= THRESHOLD)
        assert "Company_ID" not in p  # only included when the CSV has it


def test_batch_matches_predict_module(client, stub_data):
    X, _ = stub_data
    batch = X.head(10)

    body = client.post("/predict/batch", files=csv_upload(batch)).json()
    expected = predict.predict_batch(batch)

    assert [p["risk_probability"] for p in body["predictions"]] == pytest.approx(
        expected["risk_probability"].tolist()
    )


def test_batch_passes_company_id_through(client, stub_data):
    X, _ = stub_data
    batch = X.head(5).assign(Company_ID=[f"C{i}" for i in range(5)])

    body = client.post("/predict/batch", files=csv_upload(batch)).json()

    assert [p["Company_ID"] for p in body["predictions"]] == ["C0", "C1", "C2", "C3", "C4"]


def test_batch_threshold_query_param(client, stub_data):
    X, _ = stub_data
    body = client.post(
        "/predict/batch", params={"threshold": 0.0}, files=csv_upload(X.head(5))
    ).json()

    assert body["n_at_risk"] == 5


def test_batch_empty_file_is_400(client):
    response = client.post("/predict/batch", files={"file": ("empty.csv", b"", "text/csv")})

    assert response.status_code == 400
    assert "empty" in response.json()["detail"].lower()


def test_batch_header_only_csv_is_400(client):
    header_only = (",".join(FEATURES) + "\n").encode()
    response = client.post("/predict/batch", files={"file": ("h.csv", header_only, "text/csv")})

    assert response.status_code == 400
    assert "empty" in response.json()["detail"].lower()


def test_batch_missing_columns_is_400_naming_them(client, stub_data):
    X, _ = stub_data
    batch = X.head(5).drop(columns=["Revenue", "Interest_Rate"])

    response = client.post("/predict/batch", files=csv_upload(batch))

    assert response.status_code == 400
    detail = response.json()["detail"]
    assert "Revenue" in detail and "Interest_Rate" in detail


def test_batch_unreadable_file_is_400(client):
    response = client.post(
        "/predict/batch", files={"file": ("bad.csv", b"\xff\xfe\x00garbage\x00", "text/csv")}
    )

    assert response.status_code == 400


def test_batch_non_numeric_values_are_400(client, stub_data):
    X, _ = stub_data
    batch = X.head(3).astype({"Revenue": object})
    batch.loc[batch.index[0], "Revenue"] = "unknown"

    response = client.post("/predict/batch", files=csv_upload(batch))

    assert response.status_code == 400


def test_batch_without_file_is_422(client):
    assert client.post("/predict/batch").status_code == 422


def test_batch_returns_503_when_model_files_missing(no_model_client, stub_data):
    X, _ = stub_data
    response = no_model_client.post("/predict/batch", files=csv_upload(X.head(3)))

    assert response.status_code == 503


# schema ----------------------------------------------------------------------------------


def test_request_schema_lists_exactly_the_contract_features():
    schema = app.openapi()["components"]["schemas"]["CompanyFeatures"]

    assert list(schema["properties"]) == FEATURES
    assert set(schema["required"]) == set(FEATURES)
