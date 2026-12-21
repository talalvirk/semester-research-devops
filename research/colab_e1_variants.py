# Second Colab cell: run it in the SAME session, right after colab_export_cell.py.
# E2, E3d and E2n already match the paper exactly, so the split and pipeline are
# right. This cell tries the plausible ways E1 could have been built (column
# order; whether Aspect = -1 was set to missing) and keeps a variant ONLY if it
# reproduces the paper's E1 numbers (accuracy 0.9308, AUC 0.9815) and the
# McNemar discordant counts (116 / 147). Then it does the same for E1n.

CSV_ORDER = [c for c in pd.read_csv(CSV_URL, nrows=1).columns
             if c in SHARED + RAW]                # original CSV column order
VARIANTS = {
    "shared+wind, aspect -1 kept":        SHARED + ["WD", "WS10m", "Aspect"],
    "CSV order, aspect -1 -> missing":    [("Aspect_E1" if c == "Aspect" else c) for c in CSV_ORDER],
    "CSV order, aspect -1 kept":          CSV_ORDER,
    "wind first, aspect -1 -> missing":   ["WD", "WS10m", "Aspect_E1"] + SHARED,
}
e2_pred = pd.read_csv(f"{OUT}/predictions/E2_test_predictions.csv")["y_pred"].values
y_te = y.loc[idx_test].values

def fit_eval(cols):
    pipe = Pipeline([("imputer", SimpleImputer(strategy="median")),
                     ("rf", RandomForestClassifier(n_estimators=500,
                      class_weight="balanced_subsample", random_state=SEED, n_jobs=-1))])
    pipe.fit(X.loc[idx_train, cols], y.loc[idx_train])
    p = pipe.predict_proba(X.loc[idx_test, cols])[:, 1]
    return p, (p >= 0.5).astype(int)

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
    s = json.load(open(f"{OUT}/export_summary.json"))
    s["e1_construction"] = {"variant": label, "E1_columns": cols}
    s["recomputed_from_exported_files"]["E1"] = {"accuracy": round(float((pred == y_te).mean()), 4),
                                                 "auc": round(float(roc_auc_score(y_te, p)), 4)}
    s["recomputed_from_exported_files"]["E1n"] = {"accuracy": round(float(accn), 4),
                                                  "auc": round(float(aucn), 4)}
    json.dump(s, open(f"{OUT}/export_summary.json", "w"), indent=2)
    shutil.make_archive("research_export", "zip", OUT)
    files.download("research_export.zip")
