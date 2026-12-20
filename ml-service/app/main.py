"""Internal ML inference service for wildfire building-damage prediction.

Only the PHP backend calls this service, over the private Docker network.
It is not published on a host port in compose.yaml.
"""
from __future__ import annotations

import json
import math
import os
from functools import lru_cache
from pathlib import Path
from typing import Optional

import joblib
import pandas as pd
from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

from .features import E2_FEATURES, ENGINEERED, RAW_INPUT_FEATURES, add_wind_features

MODEL_DIR = Path(os.getenv("MODEL_DIR", Path(__file__).resolve().parents[1] / "models"))
MODEL_FILE = os.getenv("MODEL_FILE", "wildfire_rf_e2.joblib")
THRESHOLD = float(os.getenv("DECISION_THRESHOLD", "0.5"))
NULLABLE = {"PFTk9", "Aspect"}  # Aspect may be -1 (flat); PFTk9 is missing in the source data

app = FastAPI(title="Wildfire damage ML service", version="1.0.0")


@lru_cache(maxsize=1)
def load_model():
    return joblib.load(MODEL_DIR / MODEL_FILE)


@lru_cache(maxsize=1)
def load_card() -> dict:
    return json.loads((MODEL_DIR / "model_card.json").read_text())


def check_token(x_internal_token: Optional[str] = Header(default=None)) -> None:
    expected = os.getenv("ML_SERVICE_TOKEN", "")
    if expected and x_internal_token != expected:
        raise HTTPException(status_code=401, detail="invalid internal token")


class PredictRequest(BaseModel):
    inputs: dict[str, Optional[float]] = Field(..., description="Raw feature values keyed by name")
    explain: bool = True


def _validate(inputs: dict[str, Optional[float]]) -> dict[str, float]:
    missing = [f for f in RAW_INPUT_FEATURES if f not in inputs]
    unknown = [k for k in inputs if k not in RAW_INPUT_FEATURES]
    if missing or unknown:
        raise HTTPException(status_code=422, detail={"missing": missing, "unknown": unknown})
    clean: dict[str, float] = {}
    for f in RAW_INPUT_FEATURES:
        v = inputs[f]
        if v is None:
            if f not in NULLABLE:
                raise HTTPException(status_code=422, detail=f"{f} must not be null")
            v = -1.0 if f == "Aspect" else float("nan")
        elif not math.isfinite(v):
            raise HTTPException(status_code=422, detail=f"{f} must be a finite number")
        clean[f] = float(v)
    if not (0 <= clean["WD"] <= 360):
        raise HTTPException(status_code=422, detail="WD must be within 0-360 degrees")
    if clean["WS10m"] < 0:
        raise HTTPException(status_code=422, detail="WS10m must be non-negative")
    if not (clean["Aspect"] == -1 or 0 <= clean["Aspect"] <= 360):
        raise HTTPException(status_code=422, detail="Aspect must be -1 (flat) or 0-360")
    return clean


def _nan_to_none(x: float) -> Optional[float]:
    return None if (x is None or (isinstance(x, float) and math.isnan(x))) else round(float(x), 6)


@app.get("/health")
def health() -> dict:
    load_model()
    return {"status": "ok", "model_version": load_card()["model_version"]}


@app.get("/model-info", dependencies=[Depends(check_token)])
def model_info() -> dict:
    card = load_card()
    return {k: card[k] for k in ("model_name", "model_version", "description", "target",
                                 "features", "raw_inputs", "rf_params", "training",
                                 "heldout_metrics_random_split", "validation_note")}


@app.post("/predict", dependencies=[Depends(check_token)])
def predict(req: PredictRequest) -> dict:
    clean = _validate(req.inputs)
    raw = pd.DataFrame([clean])
    feats = add_wind_features(raw)[E2_FEATURES]
    model = load_model()
    proba = float(model.predict_proba(feats)[0, 1])

    result = {
        "probability_damage": round(proba, 4),
        "predicted_class": int(proba >= THRESHOLD),
        "predicted_label": "damage" if proba >= THRESHOLD else "no damage",
        "threshold": THRESHOLD,
        "engineered_features": {f: _nan_to_none(feats.iloc[0][f]) for f in ENGINEERED},
        "model_version": load_card()["model_version"],
    }
    if req.explain:
        # Local sensitivity: change in predicted probability when one model input is
        # replaced by its training median (others held fixed). Descriptive, not causal.
        medians = load_card()["train_medians"]
        rows = []
        for f in E2_FEATURES:
            alt = feats.copy()
            alt[f] = medians[f]
            rows.append(alt)
        alt_proba = model.predict_proba(pd.concat(rows, ignore_index=True))[:, 1]
        contrib = sorted(({"feature": f, "delta_vs_median": round(proba - float(p), 4)}
                          for f, p in zip(E2_FEATURES, alt_proba)),
                         key=lambda d: abs(d["delta_vs_median"]), reverse=True)
        result["top_contributions"] = contrib[:8]
        result["explanation_method"] = ("Probability change when each input is replaced by its "
                                        "training median (local sensitivity, not causal).")
    return result
