"""Tests for the Streamlit app helpers and UI. No real API is needed: requests is stubbed."""
import re
import sys
from pathlib import Path

import pandas as pd
import pytest
import requests

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "app"))
sys.path.insert(0, str(ROOT / "scripts"))

import api_client  # noqa: E402
import make_sample_batch  # noqa: E402

APP_FILE = str(ROOT / "app" / "streamlit_app.py")


class FakeResponse:
    def __init__(self, status_code=200, payload=None):
        self.status_code = status_code
        self._payload = payload if payload is not None else {}

    def json(self):
        return self._payload


HEALTH_OK = {"status": "ok", "model_loaded": True, "threshold": 0.25}
PREDICT_OK = {"risk_probability": 0.31, "risk_label": 1, "threshold": 0.25}


@pytest.fixture(autouse=True)
def default_api_url(monkeypatch):
    monkeypatch.delenv("RISK_API_URL", raising=False)


@pytest.fixture
def api(monkeypatch):
    """Stub requests.get/post and record the calls the app makes."""
    calls = {"get": [], "post": []}
    replies = {"get": FakeResponse(200, HEALTH_OK), "post": FakeResponse(200, PREDICT_OK)}

    def fake_get(url, **kwargs):
        calls["get"].append((url, kwargs))
        return replies["get"]

    def fake_post(url, **kwargs):
        calls["post"].append((url, kwargs))
        return replies["post"]

    monkeypatch.setattr(requests, "get", fake_get)
    monkeypatch.setattr(requests, "post", fake_post)
    monkeypatch.delenv("RISK_API_URL", raising=False)
    return calls, replies


# ---------- contract and helpers ----------

def test_feature_list_matches_contract_doc():
    text = (ROOT / "docs" / "DEPLOYMENT_CONTRACT.md").read_text()
    section = text.split("## Input features")[1].split("## `risk_data/predict.py`")[0]
    in_doc = set(re.findall(r"`([A-Za-z_]+)`", section.split("|--------|")[1]))
    assert in_doc == set(api_client.FEATURES)
    # The contract text says "15", but its own table lists 14 (1 sector + 13 numeric):
    # 20 dataset columns - Company_ID, Date, label - 3 dropped leakage columns = 14.
    assert len(api_client.FEATURES) == 14


def test_sample_script_uses_same_features_as_app():
    assert make_sample_batch.FEATURE_COLUMNS == api_client.FEATURES


def test_api_url_defaults_and_env_override(monkeypatch):
    monkeypatch.delenv("RISK_API_URL", raising=False)
    assert api_client.get_api_url() == "http://localhost:8000"
    monkeypatch.setenv("RISK_API_URL", "http://api:8000/")
    assert api_client.get_api_url() == "http://api:8000"


def test_unreachable_api_raises_friendly_error(monkeypatch):
    def boom(*args, **kwargs):
        raise requests.ConnectionError("refused")

    monkeypatch.setattr(requests, "get", boom)
    with pytest.raises(api_client.ApiError, match="Cannot reach the risk API"):
        api_client.get_health()


@pytest.mark.parametrize(
    "status, payload, expected",
    [
        (503, {"detail": "model missing"}, "train_final"),
        (400, {"detail": "CSV is empty"}, "CSV is empty"),
        (422, {"detail": [{"loc": ["body", "Revenue"], "msg": "field required"}]}, "Revenue"),
        (500, {}, "500"),
    ],
)
def test_error_responses_become_readable_messages(monkeypatch, status, payload, expected):
    monkeypatch.setattr(requests, "post", lambda *a, **k: FakeResponse(status, payload))
    with pytest.raises(api_client.ApiError) as err:
        api_client.predict_one({}, threshold=None)
    assert expected in str(err.value)


def test_threshold_is_sent_only_when_given(monkeypatch):
    seen = []
    monkeypatch.setattr(requests, "post", lambda url, **k: seen.append(k) or FakeResponse(200, PREDICT_OK))
    api_client.predict_one({}, threshold=None)
    api_client.predict_one({}, threshold=0.4)
    assert not seen[0].get("params")
    assert seen[1]["params"] == {"threshold": 0.4}


def test_batch_upload_sends_file_field(monkeypatch):
    seen = {}

    def fake_post(url, **kwargs):
        seen.update(url=url, **kwargs)
        return FakeResponse(200, {"n_rows": 1, "n_at_risk": 0, "predictions": []})

    monkeypatch.setattr(requests, "post", fake_post)
    api_client.predict_batch("companies.csv", b"a,b\n1,2\n", threshold=None)
    assert seen["url"] == "http://localhost:8000/predict/batch"
    assert seen["files"]["file"][0] == "companies.csv"


def test_risk_message_is_plain_language():
    flagged = api_client.risk_message(0.31, 1, 0.25)
    cleared = api_client.risk_message(0.10, 0, 0.25)
    assert "at risk" in flagged and "31.0%" in flagged and "25.0%" in flagged
    assert "not flagged" in cleared and "does not mean" in cleared


# ---------- sample batch script ----------

def test_make_sample_batch_writes_only_feature_columns(tmp_path):
    rng_rows = 40
    df = pd.DataFrame({c: range(rng_rows) for c in make_sample_batch.FEATURE_COLUMNS})
    df["Industry_Sector"] = "Energy"
    df["Company_ID"] = range(rng_rows)
    df["Date"] = "2020-01-01"
    df["Debt_Equity_Ratio"] = 1.0
    df["Cash_Flow"] = 1.0
    df["Total_Liabilities"] = 1.0
    df["Financial_Risk_Label"] = 0
    out = make_sample_batch.make_sample_batch(df, n_rows=10, seed=42)
    assert list(out.columns) == make_sample_batch.FEATURE_COLUMNS
    assert len(out) == 10
    assert out.equals(make_sample_batch.make_sample_batch(df, n_rows=10, seed=42))
    for dropped in ["Debt_Equity_Ratio", "Cash_Flow", "Total_Liabilities", "Financial_Risk_Label"]:
        assert dropped not in out.columns


def test_make_sample_batch_missing_columns_has_clear_error():
    with pytest.raises(ValueError, match="Revenue"):
        make_sample_batch.make_sample_batch(pd.DataFrame({"Industry_Sector": ["Energy"]}), n_rows=1)


# ---------- the Streamlit page ----------

def run_app():
    # Only the page tests need streamlit (pinned in the env yml by the predict-module PR);
    # the helper and script tests above run without it.
    pytest.importorskip("streamlit", reason="streamlit is not installed in this environment")
    from streamlit.testing.v1 import AppTest

    return AppTest.from_file(APP_FILE, default_timeout=30).run()


def test_page_loads_with_caveat_and_form(api):
    at = run_app()
    assert not at.exception
    assert any("screening aids, not validated predictions" in w.value for w in at.warning)
    assert len(at.number_input) == 13
    assert at.selectbox[0].options == api_client.SECTORS


def test_page_shows_message_when_api_is_down(api, monkeypatch):
    def boom(*args, **kwargs):
        raise requests.ConnectionError("refused")

    monkeypatch.setattr(requests, "get", boom)
    monkeypatch.setattr(requests, "post", boom)
    at = run_app()
    assert not at.exception
    assert any("Cannot reach the risk API" in e.value for e in at.error)
    at.button[0].click().run()
    assert not at.exception
    assert any("Cannot reach the risk API" in e.value for e in at.error)


def test_single_prediction_shows_probability_and_label(api):
    calls, _ = api
    at = run_app()
    at.button[0].click().run()
    assert not at.exception
    post_url, post_kwargs = calls["post"][-1]
    assert post_url.endswith("/predict")
    assert set(post_kwargs["json"]) == set(api_client.FEATURES)
    assert at.metric[0].value == "31.0%"
    assert any("flagged as at risk" in e.value for e in at.error)


def test_threshold_slider_is_sent_when_default_is_unticked(api):
    calls, _ = api
    at = run_app()
    at.sidebar.checkbox[0].uncheck().run()
    at.sidebar.slider[0].set_value(0.4).run()
    at.button[0].click().run()
    assert calls["post"][-1][1]["params"] == {"threshold": 0.4}


def test_api_validation_error_is_shown_not_crashed(api):
    _, replies = api
    replies["post"] = FakeResponse(422, {"detail": [{"loc": ["body", "Revenue"], "msg": "value is not a valid float"}]})
    at = run_app()
    at.button[0].click().run()
    assert not at.exception
    assert any("Revenue" in e.value for e in at.error)


# ---------- follow-up from the review of PR #32 (issue #45) ----------

def test_slider_default_keeps_a_threshold_of_zero(api):
    _, replies = api
    replies["get"] = FakeResponse(200, {**HEALTH_OK, "threshold": 0.0})
    at = run_app()
    assert not at.exception
    assert at.sidebar.slider[0].value == 0.0


def test_slider_defaults_to_half_when_threshold_is_unknown(api, monkeypatch):
    def boom(*args, **kwargs):
        raise requests.ConnectionError("refused")

    monkeypatch.setattr(requests, "get", boom)
    at = run_app()
    assert at.sidebar.slider[0].value == 0.5


def test_combine_results_puts_scores_next_to_the_input_columns():
    inputs = pd.DataFrame({"Company_ID": [7, 8], "Revenue": [10.0, 20.0]})
    predictions = [
        {"Company_ID": 7, "row": 0, "risk_probability": 0.9, "risk_label": 1},
        {"Company_ID": 8, "row": 1, "risk_probability": 0.1, "risk_label": 0},
    ]
    table = api_client.combine_results(inputs, predictions)
    assert list(table.columns) == ["risk_probability", "risk_label", "Company_ID", "Revenue"]
    assert table["Revenue"].tolist() == [10.0, 20.0]
    assert table["risk_label"].tolist() == [1, 0]


def test_combine_results_falls_back_to_predictions_when_rows_do_not_match():
    inputs = pd.DataFrame({"Revenue": [10.0]})
    predictions = [{"row": 0, "risk_probability": 0.9, "risk_label": 1},
                   {"row": 1, "risk_probability": 0.1, "risk_label": 0}]
    table = api_client.combine_results(inputs, predictions)
    assert len(table) == 2 and "Revenue" not in table.columns
    assert len(api_client.combine_results(None, predictions)) == 2


def test_batch_results_table_shows_inputs_and_scores(api):
    at = run_app()
    at.session_state["batch_result"] = {
        "n_rows": 2, "n_at_risk": 1,
        "predictions": [{"row": 0, "risk_probability": 0.9, "risk_label": 1},
                        {"row": 1, "risk_probability": 0.1, "risk_label": 0}],
    }
    at.session_state["batch_inputs"] = pd.DataFrame({"Revenue": [10.0, 20.0]})
    at.run()
    assert not at.exception
    table = at.dataframe[0].value
    assert list(table.columns) == ["risk_probability", "risk_label", "Revenue"]
    assert [m.value for m in at.metric] == ["2", "1"]