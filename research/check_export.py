"""Check the files exported from Colab against the published protocol and results.

Run from the repository root:  python research/check_export.py
Reads only research/splits and research/predictions; changes nothing.
Exits non-zero if anything does not match.
"""
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
EXPECTED = {  # random-split results reported in the manuscript
    "E1": (0.9308, 0.9815),
    "E2": (0.9318, 0.9816),
    "E3d": (0.9312, 0.9809),
    "E1n": (0.8992, 0.9606),
    "E2n": (0.8990, 0.9603),
}
problems = []


def auc(y, p):
    pairs = sorted(zip(p, y))
    pos = sum(y)
    neg = len(y) - pos
    rank_sum, i = 0.0, 0
    while i < len(pairs):
        j = i
        while j < len(pairs) and pairs[j][0] == pairs[i][0]:
            j += 1
        avg_rank = (i + 1 + j) / 2
        rank_sum += avg_rank * sum(t for _, t in pairs[i:j])
        i = j
    return (rank_sum - pos * (pos + 1) / 2) / (pos * neg)


split_file = ROOT / "splits" / "split_indices.csv"
if not split_file.exists():
    sys.exit(f"missing {split_file}")
rows = list(csv.DictReader(split_file.open()))
counts = {"train": 0, "test": 0}
for r in rows:
    counts[r["split"]] = counts.get(r["split"], 0) + 1
print("split:", counts)
if counts != {"train": 69854, "test": 29938}:
    problems.append(f"split counts {counts} != train 69854 / test 29938")
if len({r["IDs"] for r in rows}) != len(rows):
    problems.append("duplicate IDs in split file")
test_ids = {r["IDs"] for r in rows if r["split"] == "test"}

for name, (exp_acc, exp_auc) in EXPECTED.items():
    f = ROOT / "predictions" / f"{name}_test_predictions.csv"
    if not f.exists():
        problems.append(f"missing {f.name}")
        continue
    pr = list(csv.DictReader(f.open()))
    y = [int(float(r["y_true"])) for r in pr]
    yp = [int(float(r["y_pred"])) for r in pr]
    p = [float(r["p_damage"]) for r in pr]
    acc = sum(a == b for a, b in zip(y, yp)) / len(y)
    a = auc(y, p)
    ok = abs(acc - exp_acc) < 5e-5 and abs(a - exp_auc) < 5e-5
    print(f"{name}: n={len(pr)} acc={acc:.4f} (paper {exp_acc}) "
          f"AUC={a:.4f} (paper {exp_auc}) {'OK' if ok else 'MISMATCH'}")
    if not ok:
        problems.append(f"{name} metrics differ from the paper")
    if {r["IDs"] for r in pr} != test_ids:
        problems.append(f"{name} IDs do not match the test split")

summary = ROOT / "export_summary.json"
if summary.exists():
    print("versions:", json.loads(summary.read_text()).get("versions"))

if problems:
    print("\nPROBLEMS:\n- " + "\n- ".join(problems))
    sys.exit(1)
print("\nAll exported files match the published protocol and results.")
