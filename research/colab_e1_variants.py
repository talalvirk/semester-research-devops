# Self-contained Colab cell (works in a fresh session).
# E2, E3d and E2n from colab_export_cell.py already match the paper exactly, so
# the split and pipeline are right. This cell tries the plausible ways E1 could
# have been built (column order; whether Aspect = -1 was set to missing) and
# keeps a variant ONLY if it reproduces the paper's E1 numbers (accuracy 0.9308,
# AUC 0.9815) and the McNemar discordant counts against E2 (116 / 147).
# If one matches, it also rebuilds E1n and downloads research_export_e1.zip.
# Runtime: about 6-12 minutes.

import json, os, platform, shutil

import numpy as np
import pandas as pd
import sklearn
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline

CSV_URL = ("https://raw.githubusercontent.com/talalvirk/semester-research-devops/"
           "main/dataset/CalDins_Original.csv")
SEED = 42
OUT = "export_e1"
print("python", platform.python_version(), "| sklearn", sklearn.__version__)

raw_df = pd.read_csv(CSV_URL)
df = raw_df[raw_df["Damage"] != "Inaccessible"].reset_index(drop=True)
assert len(df) == 99792

wd, ws, aspect = df["WD"].astype(float), df["WS10m"].astype(float), df["Aspect"].astype(float)
df["Wind_U"] = -ws * np.sin(np.radians(wd))
df["Wind_V"] = -ws * np.cos(np.radians(wd))
toward = (wd + 180.0) % 360.0
df["Wind_Slope_Alignment"] = np.where(aspect != -1, np.cos(np.radians(toward - aspect)), np.nan)
df["Aspect_E1"] = df["Aspect"].where(df["Aspect"] != -1)

SHARED = ["Elevation", "Slope", "TRI", "EVC", "EVH", "EVT", "WUI_Area",
          "BuildingDensity", "BTF", "BTGS", "Frs_Area", "GrsShr_Area", "RoadLength",
          "PFTk9", "CBFR", "BuildYear", "prcp", "MaxRH", "MinRH", "Srad", "tdmean",
          "Tmin", "Tmax", "VPD"]
RAW = ["WD", "WS10m", "Aspect"]
ENG = ["Wind_U", "Wind_V", "Wind_Slope_Alignment"]
CSV_ORDER = [c for c in raw_df.columns if c in SHARED + RAW]

y = df["Damage01"].astype(int)
idx_train, idx_test = train_test_split(df.index, test_size=0.30, stratify=y,
                                       random_state=SEED)
y_te = y.loc[idx_test].values


def fit_eval(cols):
    pipe = Pipeline([("imputer", SimpleImputer(strategy="median")),
                     ("rf", RandomForestClassifier(n_estimators=500,
                      class_weight="balanced_subsample", random_state=SEED, n_jobs=-1))])
    pipe.fit(df.loc[idx_train, cols], y.loc[idx_train])
    p = pipe.predict_proba(df.loc[idx_test, cols])[:, 1]
    return p, (p >= 0.5).astype(int)


p2, e2_pred = fit_eval(SHARED + ENG)
print(f"E2 check: acc {(e2_pred == y_te).mean():.4f} AUC {roc_auc_score(y_te, p2):.4f} "
      "(paper 0.9318 / 0.9816)")

VARIANTS = {
    "shared+wind, aspect -1 kept":      SHARED + ["WD", "WS10m", "Aspect"],
    "CSV order, aspect -1 -> missing":  [("Aspect_E1" if c == "Aspect" else c) for c in CSV_ORDER],
    "CSV order, aspect -1 kept":        CSV_ORDER,
    "wind first, aspect -1 -> missing": ["WD", "WS10m", "Aspect_E1"] + SHARED,
}

found = None
for label, cols in VARIANTS.items():
    p, pred = fit_eval(cols)
    acc, auc = (pred == y_te).mean(), roc_auc_score(y_te, p)
    b = int(((pred == y_te) & (e2_pred != y_te)).sum())   # E1 right, E2 wrong
    c = int(((pred != y_te) & (e2_pred == y_te)).sum())   # E1 wrong, E2 right
    ok = round(acc, 4) == 0.9308 and round(auc, 4) == 0.9815 and {b, c} == {116, 147}
    print(f"E1 [{label}]: acc {acc:.4f} AUC {auc:.4f} discordant {b}/{c} "
          f"{'MATCH' if ok else '-'}")
    if ok:
        found = (label, cols, p, pred)
        break

if found is None:
    print("\nNo variant reproduces the paper's E1. Keep E1/E1n out of the repo.")
else:
    label, cols, p, pred = found
    os.makedirs(f"{OUT}/predictions", exist_ok=True)

    def save(name, p, pred):
        pd.DataFrame({"IDs": df.loc[idx_test, "IDs"].values, "y_true": y_te,
                      "y_pred": pred, "p_damage": p.round(6)}
                     ).to_csv(f"{OUT}/predictions/{name}_test_predictions.csv", index=False)

    save("E1", p, pred)
    cols_n = [c for c in cols if c != "CBFR"]
    pn, predn = fit_eval(cols_n)
    accn, aucn = (predn == y_te).mean(), roc_auc_score(y_te, pn)
    print(f"E1n [{label}]: acc {accn:.4f} AUC {aucn:.4f} (paper 0.8992 / 0.9606)")
    save("E1n", pn, predn)
    json.dump({"e1_construction": label, "E1_columns": cols, "E1n_columns": cols_n,
               "E1": {"accuracy": round(float((pred == y_te).mean()), 4),
                      "auc": round(float(roc_auc_score(y_te, p)), 4)},
               "E1n": {"accuracy": round(float(accn), 4), "auc": round(float(aucn), 4)},
               "sklearn": sklearn.__version__},
              open(f"{OUT}/e1_export_summary.json", "w"), indent=2)
    shutil.make_archive("research_export_e1", "zip", OUT)
    from google.colab import files
    files.download("research_export_e1.zip")
