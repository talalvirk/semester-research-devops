# Research artifacts

These are the files behind the manuscript's Reproducibility and Data availability statements. They come from the original Google Colab analysis. Nothing in this folder was re-run in this repository.

| Path | What it is |
|---|---|
| `experiment_config.json` | Seed, filter, split sizes, pipeline, feature lists per experiment, library versions |
| `splits/split_indices.csv` | One row per record (`IDs`, `row_index`, `split` = train/test, optional `spatial_fold`, `grid_cell`) |
| `predictions/<EXP>_test_predictions.csv` | Per-record test-set predictions for E1, E2, E3d, E1n and E2n (`IDs`, `y_true`, `y_pred`, `p_damage`) |
| `export_summary.json` | Library versions of the export session, and accuracy/AUC recomputed from the exported files |
| `notebooks/` | The Colab notebook(s) used for the experiments (`.ipynb`) |
| `colab_export_cell.py` | Self-contained Colab cell that rebuilds the split, spatial cells/folds and the five experiments from the CSV and exports the files above |
| `check_export.py` | Checks the exported files against the paper (split sizes 69,854/29,938; accuracy and AUC per experiment) |

## Check

```bash
python research/check_export.py
```

The script uses only the Python standard library. It exits with an error if a split count, an ID set or a metric differs from the manuscript.
