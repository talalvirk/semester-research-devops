"""Train the deployment model (E2: wind-aware Random Forest) and export artefacts.

Reproduces the research protocol from notebook 03_Baseline_Random_Forest:
  * drop the 436 'Inaccessible' records (outcome never observed),
  * stratified 70/30 split with random_state=42,
  * median imputation fitted on the training rows only (inside the pipeline),
  * no resampling, no tuning on the test set.
The deployment forest is smaller than the research forest (fewer trees,
min_samples_leaf>1) so the artefact fits in Git and a container; its held-out
metrics are measured and written to the model card rather than assumed.

Usage (from repo root):
    python ml-service/training/train_model.py dataset/CalDins_Original.csv
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.metrics import (accuracy_score, balanced_accuracy_score, confusion_matrix,
                             f1_score, precision_score, recall_score, roc_auc_score,
                             average_precision_score)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "ml-service"))
from app.features import E2_FEATURES, RAW_INPUT_FEATURES, add_wind_features  # noqa: E402

RANDOM_STATE = 42
MODEL_VERSION = "1.0.0"
RF_PARAMS = dict(n_estimators=200, min_samples_leaf=3, class_weight="balanced_subsample",
                 n_jobs=-1, random_state=RANDOM_STATE)

LABELS = {
    "Elevation": ("Elevation", "m", "Terrain"), "Slope": ("Slope", "deg", "Terrain"),
    "Aspect": ("Aspect (downslope dir., -1 = flat)", "deg", "Terrain"),
    "TRI": ("Terrain ruggedness index", "", "Terrain"),
    "EVC": ("Existing vegetation cover (code)", "", "Vegetation"),
    "EVH": ("Existing vegetation height (code)", "", "Vegetation"),
    "EVT": ("Existing vegetation type (code)", "", "Vegetation"),
    "Frs_Area": ("Forest area in 100 m cell", "", "Vegetation"),
    "GrsShr_Area": ("Grass/shrub area in 100 m cell", "", "Vegetation"),
    "PFTk9": ("Fine/woody fuel ratio (9x9 kernel)", "", "Vegetation"),
    "WUI_Area": ("WUI area in 100 m cell", "", "Human footprint"),
    "BuildingDensity": ("Building density", "", "Human footprint"),
    "BTF": ("Building-to-forest ratio", "", "Human footprint"),
    "BTGS": ("Building-to-grass/shrub ratio", "", "Human footprint"),
    "RoadLength": ("Road length in 100 m cell", "", "Human footprint"),
    "CBFR": ("Composite building flammability rating (0-10)", "", "Building"),
    "BuildYear": ("Build year", "", "Building"),
    "prcp": ("Precipitation", "mm", "Weather"), "MaxRH": ("Max relative humidity", "%", "Weather"),
    "MinRH": ("Min relative humidity", "%", "Weather"), "Srad": ("Solar radiation", "W/m2", "Weather"),
    "tdmean": ("Mean dew point temperature", "degC", "Weather"),
    "Tmin": ("Min temperature", "K", "Weather"), "Tmax": ("Max temperature", "K", "Weather"),  # gridMET tmmn/tmmx are in kelvin
    "VPD": ("Vapour pressure deficit", "kPa", "Weather"),
    "WD": ("Wind direction (from, clockwise from N)", "deg", "Wind"),
    "WS10m": ("Wind speed at 10 m", "m/s", "Wind"),
}


def main(csv_path: str) -> None:
    df = pd.read_csv(csv_path)
    df = df[df["Damage"] != "Inaccessible"].reset_index(drop=True)
    y = df["Damage01"].astype(int)
    X = add_wind_features(df)[E2_FEATURES]

    idx = np.arange(len(df))
    tr, te = train_test_split(idx, test_size=0.30, stratify=y, random_state=RANDOM_STATE)

    pipe = Pipeline([("imputer", SimpleImputer(strategy="median")),
                     ("rf", RandomForestClassifier(**RF_PARAMS))])
    t0 = time.time()
    pipe.fit(X.iloc[tr], y.iloc[tr])
    fit_s = time.time() - t0

    proba = pipe.predict_proba(X.iloc[te])[:, 1]
    pred = (proba >= 0.5).astype(int)
    yt = y.iloc[te].values
    metrics = {
        "accuracy": accuracy_score(yt, pred), "balanced_accuracy": balanced_accuracy_score(yt, pred),
        "precision_damage": precision_score(yt, pred), "recall_damage": recall_score(yt, pred),
        "f1_damage": f1_score(yt, pred), "roc_auc": roc_auc_score(yt, proba),
        "avg_precision": average_precision_score(yt, proba),
    }
    metrics = {k: round(float(v), 4) for k, v in metrics.items()}
    cm = confusion_matrix(yt, pred).tolist()
    print("held-out metrics:", metrics, "confusion:", cm, f"fit {fit_s:.1f}s")

    models_dir = ROOT / "ml-service" / "models"
    models_dir.mkdir(parents=True, exist_ok=True)
    model_path = models_dir / "wildfire_rf_e2.joblib"
    joblib.dump(pipe, model_path, compress=3)

    medians = X.iloc[tr].median(numeric_only=True)
    card = {
        "model_name": "wildfire-building-damage-rf-e2",
        "model_version": MODEL_VERSION,
        "description": "Random Forest classifier of wildfire building damage (Damage01) using "
                       "wind-vector (Wind_U, Wind_V) and wind-slope alignment features.",
        "target": "Damage01 (1 = affected/minor/major/destroyed, 0 = no damage)",
        "features": E2_FEATURES, "raw_inputs": RAW_INPUT_FEATURES,
        "rf_params": {k: v for k, v in RF_PARAMS.items() if k != "n_jobs"},
        "training": {"rows_total": int(len(df)), "rows_train": int(len(tr)), "rows_test": int(len(te)),
                     "split": "stratified random 70/30, random_state=42",
                     "excluded": "436 'Inaccessible' records"},
        "heldout_metrics_random_split": metrics, "confusion_matrix": cm,
        "validation_note": "Random-split metrics overstate performance in unseen areas. Spatial "
                           "block 5-fold CV (1-degree grid cells) gave ~0.67 accuracy for the "
                           "research model; see paper/ for details.",
        "train_medians": {k: float(v) for k, v in medians.items()},
        "versions": {"python": sys.version.split()[0], "sklearn": sklearn.__version__,
                     "numpy": np.__version__, "pandas": pd.__version__},
        "file_size_mb": round(model_path.stat().st_size / 1e6, 1),
    }
    (models_dir / "model_card.json").write_text(json.dumps(card, indent=2))

    # Input schema for the PHP API's validation (ranges from the training rows).
    raw_tr = df.iloc[tr]
    schema = []
    for f in RAW_INPUT_FEATURES:
        col = raw_tr[f]
        label, unit, group = LABELS[f]
        schema.append({"name": f, "label": label, "unit": unit, "group": group,
                       "min": float(col.min()), "max": float(col.max()),
                       "default": float(col.median()), "nullable": bool(df[f].isna().any()),
                       "integer": bool(np.all(np.mod(col.dropna(), 1) == 0))})
    cfg = ROOT / "backend-php" / "config"
    cfg.mkdir(parents=True, exist_ok=True)
    (cfg / "feature_schema.json").write_text(json.dumps(schema, indent=2))

    # Catalog of held-out buildings for the application (never seen in training).
    test_df = df.iloc[te]
    cat = pd.concat([test_df[test_df["Damage01"] == k].sample(n=150, random_state=RANDOM_STATE)
                     for k in (0, 1)])
    cat = cat[["IDs", "Longitude", "Latitude", "Damage", "Damage01"] + RAW_INPUT_FEATURES]
    data_dir = ROOT / "backend-php" / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    cat.sort_values("IDs").to_csv(data_dir / "catalog.csv", index=False)
    print(f"saved model ({card['file_size_mb']} MB), model card, schema, catalog ({len(cat)} rows)")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else str(ROOT / "dataset" / "CalDins_Original.csv"))
