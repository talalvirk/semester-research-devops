# Ready-to-run Google Colab cell: rebuilds the split and the five random-split
# experiments (E1, E2, E3d, E1n, E2n) exactly as described in the manuscript's
# Methods, and exports split indices, per-record test predictions and versions.
#
# HOW TO USE: open a NEW Colab notebook, paste this whole file into one cell,
# and run it. Nothing needs editing. Runtime: roughly 10-20 minutes.
# At the end it downloads research_export.zip.
#
# It does NOT change any published result. research/check_export.py compares
# the exported predictions with the paper's numbers; only if they match are
# these files the paper's split and predictions.

import json, os, platform, shutil, time

import numpy as np
import pandas as pd
import sklearn
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import GroupKFold, train_test_split
from sklearn.pipeline import Pipeline

CSV_URL = ("https://raw.githubusercontent.com/talalvirk/semester-research-devops/"
           "main/dataset/CalDins_Original.csv")
SEED = 42
OUT = "export"

print("python", platform.python_version(), "| sklearn", sklearn.__version__,
      "| pandas", pd.__version__, "| numpy", np.__version__)
if sklearn.__version__ != "1.6.1":
    print("NOTE: the paper used scikit-learn 1.6.1; a different version can "
          "give slightly different forests. The checker will show this.")

# ---- data and protocol (manuscript Methods) --------------------------------
df = pd.read_csv(CSV_URL)
assert df.shape == (100228, 33), df.shape
df = df[df["Damage"] != "Inaccessible"].reset_index(drop=True)
assert len(df) == 99792 and int(df["Damage01"].sum()) == 58897

# Engineered wind features (same formulas as ml-service/app/features.py)
wd, ws, aspect = df["WD"].astype(float), df["WS10m"].astype(float), df["Aspect"].astype(float)
df["Wind_U"] = -ws * np.sin(np.radians(wd))
df["Wind_V"] = -ws * np.cos(np.radians(wd))
valid = aspect != -1
toward = (wd + 180.0) % 360.0
df["Wind_Slope_Alignment"] = np.where(valid, np.cos(np.radians(toward - aspect)), np.nan)

SHARED = ["Elevation", "Slope", "TRI", "EVC", "EVH", "EVT", "WUI_Area",
          "BuildingDensity", "BTF", "BTGS", "Frs_Area", "GrsShr_Area", "RoadLength",
          "PFTk9", "CBFR", "BuildYear", "prcp", "MaxRH", "MinRH", "Srad", "tdmean",
          "Tmin", "Tmax", "VPD"]
RAW = ["WD", "WS10m", "Aspect"]
ENG = ["Wind_U", "Wind_V", "Wind_Slope_Alignment"]

X = df.copy()
X["Aspect_E1"] = X["Aspect"].where(X["Aspect"] != -1)   # E1: flat aspect -> missing
# E1 uses the original CSV column order (column order changes RandomForest
# feature sampling; this order reproduces the paper, see colab_e1_variants.py)
CSV_ORDER = [c for c in pd.read_csv(CSV_URL, nrows=1).columns if c in SHARED + RAW]
E1_COLS = [("Aspect_E1" if c == "Aspect" else c) for c in CSV_ORDER]
EXPERIMENTS = {
    "E1": E1_COLS,
    "E2": SHARED + ENG,
    "E3d": SHARED,
    "E1n": [c for c in E1_COLS if c != "CBFR"],
    "E2n": [c for c in SHARED + ENG if c != "CBFR"],
}
y = df["Damage01"].astype(int)

# One stratified 70/30 split, created once and reused for every experiment
idx_train, idx_test = train_test_split(df.index, test_size=0.30, stratify=y,
                                       random_state=SEED)
print("train", len(idx_train), "test", len(idx_test), "(expected 69854 / 29938)")

# ---- 1) split indices (+ spatial cell and GroupKFold fold) ----------------
cell = (np.floor(df["Longitude"]).astype(int).astype(str) + "_" +
        np.floor(df["Latitude"]).astype(int).astype(str))
fold = np.empty(len(df), dtype=int)
for k, (_, te) in enumerate(GroupKFold(n_splits=5).split(df, y, groups=cell), start=1):
    fold[te] = k
sizes = cell.value_counts()
print("grid cells:", cell.nunique(), "(paper 37); two largest:",
      sizes.iloc[:2].tolist(), "(paper 29292, 22957)")

os.makedirs(f"{OUT}/splits", exist_ok=True)
os.makedirs(f"{OUT}/predictions", exist_ok=True)
split = pd.DataFrame({
    "IDs": df["IDs"].values,
    "row_index": df.index,
    "split": np.where(df.index.isin(idx_test), "test", "train"),
    "grid_cell_lon_lat_floor": cell.values,
    "spatial_fold": fold,
})
split.to_csv(f"{OUT}/splits/split_indices.csv", index=False)

# ---- 2) the five random-split experiments ---------------------------------
summary = {}
for name, cols in EXPERIMENTS.items():
    t0 = time.time()
    pipe = Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
        ("rf", RandomForestClassifier(n_estimators=500,
                                      class_weight="balanced_subsample",
                                      random_state=SEED, n_jobs=-1)),
    ])
    pipe.fit(X.loc[idx_train, cols], y.loc[idx_train])
    proba = pipe.predict_proba(X.loc[idx_test, cols])[:, 1]
    pred = (proba >= 0.5).astype(int)
    out = pd.DataFrame({
        "IDs": df.loc[idx_test, "IDs"].values,
        "y_true": y.loc[idx_test].values,
        "y_pred": pred,
        "p_damage": proba.round(6),
    })
    out.to_csv(f"{OUT}/predictions/{name}_test_predictions.csv", index=False)
    acc = float((out.y_true == out.y_pred).mean())
    auc = float(roc_auc_score(out.y_true, proba))
    summary[name] = {"n_features": len(cols), "accuracy": round(acc, 4),
                     "auc": round(auc, 4)}
    print(f"{name}: {len(cols)} features  accuracy {acc:.4f}  AUC {auc:.4f}  "
          f"({time.time() - t0:.0f} s)")
    del pipe

print("\nPaper: E1 0.9308/0.9815  E2 0.9318/0.9816  E3d 0.9312/0.9809  "
      "E1n 0.8992/0.9606  E2n 0.8990/0.9603")

# ---- 3) versions and summary ----------------------------------------------
json.dump({
    "versions": {"python": platform.python_version(),
                 "scikit-learn": sklearn.__version__,
                 "pandas": pd.__version__, "numpy": np.__version__},
    "recomputed_from_exported_files": summary,
    "grid_cells": int(cell.nunique()),
}, open(f"{OUT}/export_summary.json", "w"), indent=2)

# ---- 4) zip and download --------------------------------------------------
shutil.make_archive("research_export", "zip", OUT)
from google.colab import files
files.download("research_export.zip")
