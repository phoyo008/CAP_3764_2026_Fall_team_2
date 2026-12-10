"""Train and save the reduced-feature financial risk screening model."""

import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from risk_data import modeling as m
from risk_data.predict import METRICS_PATH, MODEL_PATH

load_model_data = m.load_model_data

MODEL_NAME = "gradient_boosting"
FEATURES = [
    "Industry_Sector", "Total_Assets", "Current_Assets", "Current_Liabilities",
    "Net_Income", "Revenue", "Operating_Income", "Return_on_Assets",
    "Working_Capital_Ratio", "Stock_Price_Close", "Volatility_Index",
    "GDP_Growth_Rate", "Interest_Rate", "Inflation_Rate",
]
LEAKAGE_COLUMNS = ["Debt_Equity_Ratio", "Cash_Flow", "Total_Liabilities"]


def split_final_features(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.Series]:
    """Return the 14 deployment predictors and target, excluding leakage columns."""
    X, y = m.split_features(df)
    X = X.drop(columns=LEAKAGE_COLUMNS, errors="ignore")
    missing = [column for column in FEATURES if column not in X.columns]
    unexpected = [column for column in X.columns if column not in FEATURES]
    if missing or unexpected:
        details = []
        if missing:
            details.append(f"missing required features: {', '.join(missing)}")
        if unexpected:
            details.append(f"unexpected model features: {', '.join(unexpected)}")
        raise ValueError("Final model feature schema mismatch (" + "; ".join(details) + ")")
    return X.loc[:, FEATURES].copy(), y.copy()


def fit_final_model():
    """Choose a validation threshold, refit on train+validation, and test once."""
    df = load_model_data()
    X, y = split_final_features(df)
    X_train, X_val, X_test, y_train, y_val, y_test = m.make_train_val_test_split(
        X, y, random_state=m.RANDOM_STATE
    )

    model = m.build_models(X_train)[MODEL_NAME]
    model.fit(X_train, y_train)
    validation_probabilities = model.predict_proba(X_val)[:, 1]
    threshold = m.select_threshold(y_val, validation_probabilities)

    # Once threshold selection is complete, refit using all development rows.
    X_development = pd.concat([X_train, X_val])
    y_development = pd.concat([y_train, y_val])
    model.fit(X_development, y_development)

    # The held-out test split is evaluated once after all choices are fixed.
    test_metrics = m.evaluate(model, X_test, y_test, threshold=threshold)
    metrics = {
        "threshold": float(threshold),
        "threshold_selection": "validation_max_f1",
        "features": FEATURES.copy(),
        "model": MODEL_NAME,
        "split_rows": {
            "train": int(len(X_train)),
            "validation": int(len(X_val)),
            "test": int(len(X_test)),
        },
        "test_metrics": {key: float(value) for key, value in test_metrics.items()},
    }

    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, MODEL_PATH)
    METRICS_PATH.write_text(json.dumps(metrics, indent=2) + "\n", encoding="utf-8")
    return metrics, y_val, validation_probabilities


def train_final() -> dict:
    """Train the final model, save both artifacts, and return the metrics document."""
    metrics, _, _ = fit_final_model()
    return metrics


if __name__ == "__main__":
    print(json.dumps(train_final(), indent=2))
