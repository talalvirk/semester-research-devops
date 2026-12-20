# Paste this as ONE new cell at the END of your Colab notebook, after every
# experiment has run, then run it. It only exports what is already in memory.
# It does not retrain or change any result.
#
# Before running, edit the names in the CONFIG block to match YOUR notebook.

import json, os, sys, platform
import numpy as np
import pandas as pd
import sklearn

# ---------------- CONFIG: change these names to your notebook's variables ----
DF        = df          # the filtered DataFrame (99,792 rows, still has 'IDs')
X_TEST_IDX = X_test.index   # index of the test rows (from your one 70/30 split)
X_TRAIN_IDX = X_train.index
Y_TEST    = y_test      # true Damage01 for the test rows
# Fitted pipelines per experiment and the column list each one was trained on.
MODELS = {
    "E1":  (pipe_e1,  feats_e1),
    "E2":  (pipe_e2,  feats_e2),
    "E3d": (pipe_e3d, feats_e3d),
    "E1n": (pipe_e1n, feats_e1n),
    "E2n": (pipe_e2n, feats_e2n),
}
# Optional: spatial fold assignment per row (Series aligned to DF), or None.
SPATIAL_FOLD = None     # e.g. DF["fold"]
GRID_CELL    = None     # e.g. DF["cell"]
# -----------------------------------------------------------------------------

os.makedirs("export/splits", exist_ok=True)
os.makedirs("export/predictions", exist_ok=True)

# 1) Split indices: one row per record, keyed by the original IDs column.
split = pd.DataFrame({"IDs": DF["IDs"].values, "row_index": DF.index})
split["split"] = np.where(DF.index.isin(X_TEST_IDX), "test", "train")
if SPATIAL_FOLD is not None:
    split["spatial_fold"] = pd.Series(SPATIAL_FOLD).reindex(DF.index).values
if GRID_CELL is not None:
    split["grid_cell"] = pd.Series(GRID_CELL).reindex(DF.index).values
split.to_csv("export/splits/split_indices.csv", index=False)
print("split counts:", split["split"].value_counts().to_dict(),
      "(expected train 69854, test 29938)")

# 2) Per-record test predictions for each experiment.
summary = {}
for name, (model, cols) in MODELS.items():
    Xt = DF.loc[X_TEST_IDX, cols]
    proba = model.predict_proba(Xt)[:, 1]
    pred = model.predict(Xt)
    out = pd.DataFrame({
        "IDs": DF.loc[X_TEST_IDX, "IDs"].values,
        "y_true": np.asarray(Y_TEST),
        "y_pred": pred,
        "p_damage": proba.round(6),
    })
    out.to_csv(f"export/predictions/{name}_test_predictions.csv", index=False)
    acc = float((out.y_true == out.y_pred).mean())
    from sklearn.metrics import roc_auc_score
    auc = float(roc_auc_score(out.y_true, out.p_damage))
    summary[name] = {"accuracy": round(acc, 4), "auc": round(auc, 4)}
    print(f"{name}: accuracy {acc:.4f}  AUC {auc:.4f}")

# 3) Library versions actually used in this session.
versions = {
    "python": platform.python_version(),
    "scikit-learn": sklearn.__version__,
    "pandas": pd.__version__,
    "numpy": np.__version__,
}
json.dump({"versions": versions, "recomputed_from_exported_files": summary},
          open("export/export_summary.json", "w"), indent=2)
print(versions)

# 4) Zip and download.
import shutil
shutil.make_archive("research_export", "zip", "export")
from google.colab import files
files.download("research_export.zip")
