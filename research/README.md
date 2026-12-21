# Research artifacts

These are the files behind the manuscript's Reproducibility and Data availability statements. They were exported from Google Colab on 2026-12-21 by re-running the published configuration with the paper's library versions (Python 3.13.18, scikit-learn 1.6.1, pandas 2.2.3, numpy 2.4.6). The exported predictions reproduce every published random-split accuracy and AUC and the McNemar discordant counts.

| Path | What it is |
|---|---|
| `experiment_config.json` | Seed, filter, split sizes, pipeline, feature lists per experiment, library versions |
| `splits/split_indices.csv` | One row per record: `IDs`, `row_index`, `split` (train/test), `grid_cell_lon_lat_floor`, `spatial_fold` (1–5) |
| `predictions/<EXP>_test_predictions.csv` | Per-record test-set predictions for E1, E2, E3d, E1n and E2n (`IDs`, `y_true`, `y_pred`, `p_damage`) |
| `export_summary.json` | Library versions, accuracy/AUC recomputed from the exported files, McNemar counts, and how E1 was identified |
| `e1_export_summary.json` | Output of `colab_e1_variants.py`: the E1/E1n column order that reproduces the paper |
| `colab_export_cell.py` | Self-contained Colab cell that rebuilds the split, spatial cells/folds and the five experiments from the CSV and exports the files above |
| `colab_e1_variants.py` | Cell that tested E1 column orders; only a variant matching the paper's accuracy, AUC and McNemar counts is kept |
| `check_export.py` | Checks the exported files against the paper (split sizes 69,854/29,938; accuracy and AUC per experiment) |

## Check

```bash
python research/check_export.py
```

The script uses only the Python standard library. It exits with an error if a split count, an ID set or a metric differs from the manuscript.

## Observed result (2026-12-21)

```
split: {'train': 69854, 'test': 29938}
E1:  acc=0.9308 AUC=0.9815 OK      E2:  acc=0.9318 AUC=0.9816 OK
E3d: acc=0.9312 AUC=0.9809 OK      E1n: acc=0.8992 AUC=0.9606 OK
E2n: acc=0.8990 AUC=0.9603 OK
All exported files match the published protocol and results.
```

From the exported files: E1 vs E2 McNemar 116 vs 147 (exact p = 0.064); E1n vs E2n 162 vs 154 (p = 0.69). 37 grid cells; the two largest (29,292 and 22,957 records) form folds 1 and 2.

**Note on E1.** Column order changes how a Random Forest samples features. The first export put the raw wind columns after the shared predictors and gave E1 0.9319/0.9817 and E1n 0.8989/0.9605, which do not match the paper. `colab_e1_variants.py` found that the original CSV column order, with `Aspect = -1` set to missing, reproduces the paper exactly. Those predictions replaced the first E1/E1n files, and `colab_export_cell.py` now uses that order.
