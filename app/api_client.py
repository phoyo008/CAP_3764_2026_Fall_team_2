"""HTTP helpers for the Streamlit app.

The app only talks to the risk API over HTTP (see docs/DEPLOYMENT_CONTRACT.md); it never loads
the model itself. Every failure is turned into an ApiError with a message that is safe to show.
"""
import os

import pandas as pd
import requests

DEFAULT_API_URL = "http://localhost:8000"
TIMEOUT_SECONDS = 30

# Reduced feature set from docs/DEPLOYMENT_CONTRACT.md. The three leakage columns
# (Debt_Equity_Ratio, Cash_Flow, Total_Liabilities) are deliberately absent.
SECTORS = ["Energy", "Finance", "Healthcare", "Manufacturing", "Retail", "Technology"]
NUMERIC_FEATURES = [
    "Total_Assets", "Current_Assets", "Current_Liabilities",
    "Net_Income", "Revenue", "Operating_Income",
    "Return_on_Assets", "Working_Capital_Ratio",
    "Stock_Price_Close", "Volatility_Index",
    "GDP_Growth_Rate", "Interest_Rate", "Inflation_Rate",
]
FEATURES = ["Industry_Sector"] + NUMERIC_FEATURES


class ApiError(Exception):
    """An API problem, worded for the person using the app."""


def get_api_url():
    return os.environ.get("RISK_API_URL", DEFAULT_API_URL).rstrip("/")


def _explain(response):
    """Turn an error response into one plain sentence."""
    try:
        detail = response.json().get("detail")
    except (ValueError, AttributeError):
        detail = None

    if response.status_code == 503:
        return ("The API is running, but the model files are missing. "
                "Ask the team to run `python -m risk_data.train_final`.")
    if response.status_code == 422 and isinstance(detail, list):
        problems = []
        for item in detail:
            field = ".".join(str(part) for part in item.get("loc", [])[1:]) or "input"
            problems.append(f"{field}: {item.get('msg', 'invalid value')}")
        return "The API rejected the values. " + "; ".join(problems)
    if response.status_code < 500 and detail:
        return f"The API could not use this request: {detail}"
    return f"The API returned an error (HTTP {response.status_code}). Try again, or check the API terminal."


def _call(method, path, **kwargs):
    base = get_api_url()
    try:
        response = getattr(requests, method)(f"{base}{path}", timeout=TIMEOUT_SECONDS, **kwargs)
    except requests.ConnectionError as exc:
        raise ApiError(
            f"Cannot reach the risk API at {base}. Start it with `uvicorn risk_api.main:app` "
            "or set the RISK_API_URL environment variable."
        ) from exc
    except requests.Timeout as exc:
        raise ApiError(f"The risk API at {base} took too long to answer.") from exc
    if response.status_code >= 400:
        raise ApiError(_explain(response))
    return response.json()


def get_health():
    return _call("get", "/health")


def predict_one(record, threshold=None):
    params = {"threshold": threshold} if threshold is not None else None
    return _call("post", "/predict", json=record, params=params)


def predict_batch(filename, content, threshold=None):
    params = {"threshold": threshold} if threshold is not None else None
    return _call("post", "/predict/batch", files={"file": (filename, content, "text/csv")}, params=params)


def risk_message(probability, label, threshold):
    """Plain-language reading of one prediction."""
    score = f"The risk score is {probability:.1%} and the cut-off is {threshold:.1%}."
    if label == 1:
        return f"{score} The score is at or above the cut-off, so this company is flagged as at risk."
    return (f"{score} The score is below the cut-off, so this company is not flagged. "
            "That does not mean the company is safe.")


def combine_results(inputs, predictions):
    """Put each company's score next to the input columns it was scored from.

    `inputs` is the uploaded CSV as a DataFrame and `predictions` is the API's list, where "row"
    is the 0-based position in that file. If the two do not line up, show the predictions alone.
    """
    scores = pd.DataFrame(predictions)
    if inputs is None or "row" not in scores or len(inputs) != len(scores):
        return scores
    scores = scores.set_index("row").reindex(range(len(inputs)))[["risk_probability", "risk_label"]]
    return pd.concat([scores, inputs.reset_index(drop=True)], axis=1)