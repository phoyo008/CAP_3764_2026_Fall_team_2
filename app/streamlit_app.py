"""Streamlit front end for the corporate financial risk model.

Run from the repo root:  streamlit run app/streamlit_app.py
The app only talks to the FastAPI service (set RISK_API_URL if it is not on localhost:8000).
"""
import io
from pathlib import Path

import pandas as pd
import streamlit as st

import api_client as api

CLEANED_PATH = Path(__file__).resolve().parents[1] / "data" / "processed" / "cleaned_data.csv"

# Starting values for the form if the cleaned data is not on this machine.
# They are only a place to begin typing, not typical companies.
FALLBACK_DEFAULTS = {name: 1.0 for name in api.NUMERIC_FEATURES}

CAVEAT = (
    "These scores are screening aids, not validated predictions. The model was trained on one "
    "dataset whose labels may follow a rule, it has not been tested on independent real-world "
    "data, and it misses many at-risk companies at the default cut-off. "
    "Do not use a score alone to approve or deny credit."
)

st.set_page_config(page_title="Corporate financial risk screening", layout="wide")


@st.cache_data
def form_defaults():
    """Median of each input in the cleaned data, so the form starts on a realistic company."""
    if CLEANED_PATH.exists():
        data = pd.read_csv(CLEANED_PATH, usecols=api.NUMERIC_FEATURES)
        return {name: float(value) for name, value in data.median().items()}
    return FALLBACK_DEFAULTS


def show_error(error):
    st.error(str(error))


# ---------- sidebar ----------
st.sidebar.header("Settings")
st.sidebar.caption(f"API: {api.get_api_url()}")

model_threshold = None
try:
    health = api.get_health()
    model_threshold = health.get("threshold")
    st.sidebar.success("API is running" if health.get("model_loaded") else "API is running, model not loaded")
except api.ApiError as error:
    show_error(error)

use_default = st.sidebar.checkbox(
    "Use the model's default cut-off" + (f" ({model_threshold:.2f})" if model_threshold is not None else ""),
    value=True,
    help="The default cut-off was chosen on validation data, never the test set.",
)
slider_value = st.sidebar.slider(
    "Cut-off for flagging a company", 0.0, 1.0, 0.5 if model_threshold is None else float(model_threshold), 0.01,
    disabled=use_default,
    help="Scores at or above the cut-off are flagged as at risk. A lower cut-off flags more companies.",
)
threshold = None if use_default else slider_value

# ---------- main page ----------
st.title("Corporate financial risk screening")
st.warning(CAVEAT)

single_tab, batch_tab = st.tabs(["Single company", "Batch (CSV)"])

with single_tab:
    st.subheader("Enter one company")
    defaults = form_defaults()
    sector = st.selectbox("Industry sector", api.SECTORS)
    values = {}
    columns = st.columns(3)
    for index, name in enumerate(api.NUMERIC_FEATURES):
        values[name] = columns[index % 3].number_input(
            name.replace("_", " "), value=defaults[name], format="%.4f", key=f"input_{name}"
        )

    if st.button("Predict", type="primary"):
        try:
            result = api.predict_one({"Industry_Sector": sector, **values}, threshold)
            probability = result["risk_probability"]
            st.metric("Risk score", f"{probability:.1%}")
            st.progress(min(max(probability, 0.0), 1.0))
            message = api.risk_message(probability, result["risk_label"], result["threshold"])
            (st.error if result["risk_label"] == 1 else st.success)(message)
        except api.ApiError as error:
            show_error(error)

with batch_tab:
    st.subheader("Score many companies")
    st.write(
        "Upload a CSV with these columns: " + ", ".join(f"`{c}`" for c in api.FEATURES) + ". "
        "Extra columns such as `Company_ID` are allowed. "
        "Make a sample file with `python scripts/make_sample_batch.py`."
    )
    upload = st.file_uploader("CSV file", type="csv")

    if st.button("Score file", disabled=upload is None):
        try:
            st.session_state["batch_result"] = api.predict_batch(upload.name, upload.getvalue(), threshold)
            st.session_state["batch_inputs"] = pd.read_csv(io.BytesIO(upload.getvalue()))
        except api.ApiError as error:
            st.session_state.pop("batch_result", None)
            show_error(error)

    batch = st.session_state.get("batch_result")
    if batch:
        left, right = st.columns(2)
        left.metric("Companies scored", batch["n_rows"])
        right.metric("Flagged as at risk", batch["n_at_risk"])
        # Show each score next to the company data it came from; the API only returns the scores.
        table = api.combine_results(st.session_state.get("batch_inputs"), batch["predictions"])
        st.dataframe(table, width="stretch")
        st.download_button("Download results (CSV)", table.to_csv(index=False), "risk_predictions.csv", "text/csv")