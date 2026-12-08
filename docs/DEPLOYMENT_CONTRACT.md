# Deployment contract (third submission)

Shared interface so the model artifact, `predict` module, FastAPI service and Streamlit app
can be built in parallel. If you need to change anything here, open a PR against this file first.

## Flow

```
train_final.py --> models/model.pkl + models/metrics.json
                        |
                  risk_data/predict.py   (only code that loads the model)
                        |
                  risk_api (FastAPI)     (only code that calls predict.py)
                        |
                  app/streamlit_app.py   (only talks to the API over HTTP)
```

## Model files

| File | Written by | Content |
|------|-----------|---------|
| `models/model.pkl` | `risk_data.train_final` | Fitted sklearn `Pipeline` (scale + one-hot + classifier), reduced features only |
| `models/metrics.json` | `risk_data.train_final` | `{"threshold": float, "features": [...], "model": str, "test_metrics": {...}}` |

- Both are **generated, not committed** (add `models/*` to `.gitignore`, keep `models/.gitkeep`).
  Recreate with `python -m risk_data.train_final`, like `data/` is recreated with collect/clean.
- Write with `joblib.dump(pipeline, MODEL_PATH)`, read with `joblib.load(MODEL_PATH)`.
- Paths are constants in `risk_data/predict.py`: `MODEL_PATH`, `METRICS_PATH`. Nobody hardcodes them elsewhere.
- Only load files this team produced (pickle can execute code on load).
- The threshold is chosen on the **validation split** (`modeling.select_threshold(y_val, proba_val)`), never on the
  test set. The test set is scored once, by `train_final`, at that threshold (see "Evaluation protocol" in
  `docs/MODELING_NOTES.md`).

## Input features (reduced set, 14 columns)

Dropped on purpose (label leakage, see notebook 06): `Debt_Equity_Ratio`, `Cash_Flow`, `Total_Liabilities`.
Known limit: `Net_Income` and `Return_on_Assets` still carry the cash-flow half of the labelling rule
(see "How the target was constructed" in `docs/MODELING_NOTES.md`); they stay in unless the team changes this
contract by PR, and the app, summary and deck must say so.
Identifiers (`Company_ID`, `Date`) and the target are not model inputs.

| Column | Type |
|--------|------|
| `Industry_Sector` | string (categorical; unseen values are ignored by the encoder) |
| `Total_Assets`, `Current_Assets`, `Current_Liabilities` | float |
| `Net_Income`, `Revenue`, `Operating_Income` | float |
| `Return_on_Assets`, `Working_Capital_Ratio` | float |
| `Stock_Price_Close`, `Volatility_Index` | float |
| `GDP_Growth_Rate`, `Interest_Rate`, `Inflation_Rate` | float |

`train_final.py` must confirm this list against `X.columns` and write it to `metrics.json["features"]`;
`predict.py` reads the list from there so the code and artifact cannot drift apart.

## `risk_data/predict.py`

```python
MODEL_PATH: Path   # models/model.pkl
METRICS_PATH: Path # models/metrics.json

def load_artifacts() -> tuple[Pipeline, dict]: ...      # cached after first call

def predict_one(record: dict, threshold: float | None = None) -> dict:
    # -> {"risk_probability": float, "risk_label": 0|1, "threshold": float}

def predict_batch(df: pd.DataFrame, threshold: float | None = None) -> pd.DataFrame:
    # returns a copy of df plus columns: risk_probability, risk_label
```

- Raise `ValueError` listing missing columns; extra columns are ignored (so `Company_ID` can pass through a batch file).
- `threshold=None` means use the value in `metrics.json`.
- Missing artifact raises `FileNotFoundError` with the command to regenerate it.

## FastAPI (`src/risk_api/`, run: `uvicorn risk_api.main:app`)

| Method + path | Request | Response (200) |
|---------------|---------|----------------|
| `GET /health` | none | `{"status": "ok", "model_loaded": true, "threshold": 0.xx}` |
| `POST /predict` | JSON body with the 14 features, optional `threshold` query param | `{"risk_probability": 0.31, "risk_label": 1, "threshold": 0.25}` |
| `POST /predict/batch` | multipart CSV upload (`file`), optional `threshold` query param | `{"n_rows": 120, "n_at_risk": 19, "predictions": [{"row": 0, "risk_probability": ..., "risk_label": ...}, ...]}` (include `Company_ID` per row if present) |

Errors: `422` for invalid or missing fields (Pydantic), `400` for an unreadable/empty CSV or missing
columns (body `{"detail": "..."}`), `503` if the model files are missing.

## Streamlit (`app/streamlit_app.py`, run: `streamlit run app/streamlit_app.py`)

- API base URL from env var `RISK_API_URL`, default `http://localhost:8000`.
- Single-company form, batch CSV upload with results table + download, threshold slider.
- Show a clear message if the API is unreachable. Include a plain-language caveat that scores are
  screening aids, not validated predictions (see executive summary limitations).

## Dependencies

Add with pinned versions to `environment-cap3764-final-project.yml` (one PR, owned by Pablo):
`fastapi`, `uvicorn`, `python-multipart`, `pydantic`, `httpx` (for `TestClient`), `streamlit`, `joblib`, `requests`.

## Ownership

| Piece | Owner |
|-------|-------|
| `train_final.py`, notebook 08, `model.pkl`, `metrics.json` | Helen |
| `predict.py`, env pins, CI/Docker, `DEMO.md` | Pablo |
| `src/risk_api/` | Jorlfran |
| `app/streamlit_app.py` | Lilly |
