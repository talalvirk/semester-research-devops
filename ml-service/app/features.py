"""Wind-aware feature engineering shared by training and inference.

Source conventions (verified against the data providers' documentation):
  * WD     - gridMET daily mean wind direction, degrees clockwise from north,
             direction the wind blows FROM.
  * Aspect - LANDFIRE aspect, downslope direction in degrees from north;
             -1 means flat terrain (slope <= 2 degrees, aspect undefined).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

RAW_WIND_TERRAIN = ["WD", "WS10m", "Aspect"]
ENGINEERED = ["Wind_U", "Wind_V", "Wind_Slope_Alignment"]

# Predictors shared by the baseline (E1) and engineered (E2) feature sets.
SHARED_FEATURES = [
    "Elevation", "Slope", "TRI", "EVC", "EVH", "EVT", "WUI_Area",
    "BuildingDensity", "BTF", "BTGS", "Frs_Area", "GrsShr_Area", "RoadLength",
    "PFTk9", "CBFR", "BuildYear", "prcp", "MaxRH", "MinRH", "Srad", "tdmean",
    "Tmin", "Tmax", "VPD",
]
E2_FEATURES = SHARED_FEATURES + ENGINEERED
RAW_INPUT_FEATURES = SHARED_FEATURES + RAW_WIND_TERRAIN   # what a user/API supplies


def add_wind_features(df: pd.DataFrame) -> pd.DataFrame:
    """Return a copy of ``df`` with Wind_U, Wind_V and Wind_Slope_Alignment added.

    Wind_U / Wind_V: eastward / northward components of the vector the wind is
    travelling TOWARD (meteorological 'from' direction converted).
    Wind_Slope_Alignment: cosine of the angle between the wind travel direction
    and the downslope direction (+1 wind blowing downslope, -1 blowing upslope,
    0 cross-slope). NaN where aspect is undefined (flat terrain).
    """
    out = df.copy()
    wd = pd.to_numeric(out["WD"], errors="coerce").astype(float)
    ws = pd.to_numeric(out["WS10m"], errors="coerce").astype(float)
    aspect = pd.to_numeric(out["Aspect"], errors="coerce").astype(float)

    rad = np.radians(wd)
    out["Wind_U"] = -ws * np.sin(rad)
    out["Wind_V"] = -ws * np.cos(rad)

    valid = aspect.notna() & (aspect != -1)
    toward = (wd + 180.0) % 360.0
    align = pd.Series(np.nan, index=out.index, dtype=float)
    align[valid] = np.cos(np.radians(toward[valid] - aspect[valid]))
    out["Wind_Slope_Alignment"] = align
    return out


def to_model_frame(raw: pd.DataFrame) -> pd.DataFrame:
    """Raw inputs (24 shared + WD, WS10m, Aspect) -> the 27 E2 model columns."""
    missing = [c for c in RAW_INPUT_FEATURES if c not in raw.columns]
    if missing:
        raise ValueError(f"missing input columns: {missing}")
    return add_wind_features(raw)[E2_FEATURES]
