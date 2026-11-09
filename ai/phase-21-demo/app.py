"""In-process FastAPI interface for the locally generated synthetic model."""
from __future__ import annotations

from pathlib import Path

import joblib
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

ARTIFACT = Path(__file__).parent / "artifacts/synthetic-classifier.joblib"
app = FastAPI(title="SERUMAYGED AI Synthetic Demo", version="0.1.0")


class PredictionRequest(BaseModel):
    features: list[float] = Field(min_length=6, max_length=6)


@app.get("/healthz")
def health() -> dict[str, str]:
    return {"status": "healthy" if ARTIFACT.is_file() else "not_trained", "scope": "synthetic-local-demo"}


@app.post("/predict")
def predict(request: PredictionRequest) -> dict[str, float | int]:
    if not ARTIFACT.is_file():
        raise HTTPException(status_code=503, detail="Train the local synthetic model first")
    model = joblib.load(ARTIFACT)
    probability = float(model.predict_proba([request.features])[0][1])
    return {"prediction": int(probability >= 0.5), "positive_probability": probability}
