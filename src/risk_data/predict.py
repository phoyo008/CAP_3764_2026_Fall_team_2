"""Inference helpers for the deployed risk model.

Owner: Pablo (feature/predict-module)

This is the only module that loads ``models/model.pkl``. The API and the Streamlit app go
through it (see docs/DEPLOYMENT_CONTRACT.md). The model files are produced by
``python -m risk_data.train_final`` and are not committed. Only load files this team
generated: pickle can run code when it is loaded.
"""

import json
from functools import lru_cache
from pathlib import Path

import joblib
import pandas as pd
from sklearn.pipeline import Pipeline

MODELS_DIR = Path(__file__).resolve().parents[2] / "models"
MODEL_PATH = MODELS_DIR / "model.pkl"
METRICS_PATH = MODELS_DIR / "metrics.json"

PROBABILITY_COLUMN = "risk_probability"
LABEL_COLUMN = "risk_label"
REGENERATE_HINT = "Run `python -m risk_data.train_final` to create it."


@lru_cache(maxsize=1)
def load_artifacts() -> tuple[Pipeline, dict]:
    """Load the fitted pipeline and its metrics (threshold, feature list). Cached."""
    for path in (MODEL_PATH, METRICS_PATH):
        if not path.exists():
            raise FileNotFoundError(f"{path} not found. {REGENERATE_HINT}")
    model = joblib.load(MODEL_PATH)
    metrics = json.loads(METRICS_PATH.read_text())
    return model, metrics


def _resolve_threshold(threshold: float | None, metrics: dict) -> float:
    value = metrics["threshold"] if threshold is None else threshold
    if not 0.0 <= value <= 1.0:
        raise ValueError(f"threshold must be between 0 and 1, got {value}")
    return float(value)


def _check_columns(df: pd.DataFrame, features: list[str]) -> None:
    missing = [c for c in features if c not in df.columns]
    if missing:
        raise ValueError(f"Missing required columns: {', '.join(missing)}")


def predict_batch(df: pd.DataFrame, threshold: float | None = None) -> pd.DataFrame:
    """Score every row. Returns a copy of ``df`` plus risk_probability and risk_label.

    Extra columns (for example Company_ID) pass through untouched. ``threshold=None``
    uses the value stored in metrics.json.
    """
    model, metrics = load_artifacts()
    cutoff = _resolve_threshold(threshold, metrics)
    if df.empty:
        raise ValueError("Input is empty: provide at least one row.")
    _check_columns(df, metrics["features"])

    probability = model.predict_proba(df[metrics["features"]])[:, 1]
    return df.assign(
        **{
            PROBABILITY_COLUMN: probability,
            LABEL_COLUMN: (probability >= cutoff).astype(int),
        }
    )


def predict_one(record: dict, threshold: float | None = None) -> dict:
    """Score a single company given as a dict of feature name to value."""
    scored = predict_batch(pd.DataFrame([record]), threshold)
    _, metrics = load_artifacts()
    return {
        PROBABILITY_COLUMN: float(scored[PROBABILITY_COLUMN].iloc[0]),
        LABEL_COLUMN: int(scored[LABEL_COLUMN].iloc[0]),
        "threshold": _resolve_threshold(threshold, metrics),
    }
