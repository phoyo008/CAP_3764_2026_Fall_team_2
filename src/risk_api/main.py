"""HTTP API for the corporate financial risk model.

Owner: Jorlfran (feature/fastapi-service)

Run from the repo root:  uvicorn risk_api.main:app   (interactive docs at /docs)

This service never loads the model itself: every prediction goes through ``risk_data.predict``,
the only module that reads ``models/model.pkl`` (see docs/DEPLOYMENT_CONTRACT.md). The model is
loaded lazily on the first request, so the API still starts when the files are missing and
answers 503 with the command to regenerate them.
"""

import io
from typing import Annotated

import pandas as pd
from fastapi import FastAPI, File, HTTPException, Query, UploadFile
from pydantic import BaseModel, ConfigDict, Field

from risk_data import predict

app = FastAPI(
    title="Corporate Financial Risk API",
    version="1.0.0",
    description=(
        "Scores companies for financial risk with the reduced-feature model "
        "(leakage columns removed). Scores are screening aids, not validated predictions."
    ),
)

# Optional query parameter shared by both prediction endpoints; out-of-range values give 422.
Threshold = Annotated[
    float | None,
    Query(ge=0.0, le=1.0, description="Cut-off for risk_label. Defaults to the trained threshold."),
]


class CompanyFeatures(BaseModel):
    """The 14 model inputs from the deployment contract. Extra fields (e.g. Company_ID) are ignored."""

    # NaN/inf are rejected here so the model never sees them.
    model_config = ConfigDict(extra="ignore", allow_inf_nan=False)

    Industry_Sector: str = Field(min_length=1, examples=["Technology"])
    Total_Assets: float
    Current_Assets: float
    Current_Liabilities: float
    Net_Income: float
    Revenue: float
    Operating_Income: float
    Return_on_Assets: float
    Working_Capital_Ratio: float
    Stock_Price_Close: float
    Volatility_Index: float
    GDP_Growth_Rate: float
    Interest_Rate: float
    Inflation_Rate: float


class HealthResponse(BaseModel):
    status: str
    model_loaded: bool
    threshold: float


class PredictionResponse(BaseModel):
    risk_probability: float
    risk_label: int
    threshold: float


class BatchPrediction(BaseModel):
    Company_ID: str | None = None
    row: int
    risk_probability: float
    risk_label: int


class BatchResponse(BaseModel):
    n_rows: int
    n_at_risk: int
    predictions: list[BatchPrediction]


def _model_unavailable(exc: FileNotFoundError) -> HTTPException:
    # predict.load_artifacts already words the message with the regenerate command.
    return HTTPException(status_code=503, detail=str(exc))


def _read_csv(content: bytes) -> pd.DataFrame:
    """Parse an uploaded CSV, turning every parsing problem into a 400."""
    if not content.strip():
        raise HTTPException(status_code=400, detail="The CSV file is empty.")
    try:
        # utf-8-sig strips the byte-order mark Excel adds when saving CSV files.
        df = pd.read_csv(io.BytesIO(content), encoding="utf-8-sig")
    except (UnicodeDecodeError, pd.errors.ParserError, pd.errors.EmptyDataError) as exc:
        raise HTTPException(status_code=400, detail=f"Could not read the CSV file: {exc}") from exc
    if df.empty:
        raise HTTPException(status_code=400, detail="The CSV file is empty: it has no data rows.")
    return df


@app.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    """Report whether the model files load, and the default threshold."""
    try:
        _, metrics = predict.load_artifacts()
    except FileNotFoundError as exc:
        raise _model_unavailable(exc) from exc
    return HealthResponse(status="ok", model_loaded=True, threshold=metrics["threshold"])


@app.post("/predict", response_model=PredictionResponse)
def predict_company(company: CompanyFeatures, threshold: Threshold = None) -> PredictionResponse:
    """Score one company."""
    try:
        result = predict.predict_one(company.model_dump(), threshold)
    except FileNotFoundError as exc:
        raise _model_unavailable(exc) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return PredictionResponse(**result)


@app.post("/predict/batch", response_model=BatchResponse, response_model_exclude_none=True)
def predict_csv(
    file: Annotated[UploadFile, File(description="CSV with the 14 feature columns")],
    threshold: Threshold = None,
) -> BatchResponse:
    """Score every row of an uploaded CSV. A Company_ID column, if present, is echoed back."""
    df = _read_csv(file.file.read())
    try:
        scored = predict.predict_batch(df, threshold)
    except FileNotFoundError as exc:
        raise _model_unavailable(exc) from exc
    except ValueError as exc:
        # Missing columns, or values the model cannot use (text in a numeric column, blanks).
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    has_id = "Company_ID" in scored.columns
    predictions = [
        BatchPrediction(
            Company_ID=str(row["Company_ID"]) if has_id else None,
            row=index,
            risk_probability=float(row[predict.PROBABILITY_COLUMN]),
            risk_label=int(row[predict.LABEL_COLUMN]),
        )
        for index, (_, row) in enumerate(scored.iterrows())
    ]
    return BatchResponse(
        n_rows=len(predictions),
        n_at_risk=sum(p.risk_label for p in predictions),
        predictions=predictions,
    )
