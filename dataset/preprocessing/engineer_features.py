"""Create the wind-aware engineered dataset from the original CalDINS CSV.

Usage:
    python dataset/preprocessing/engineer_features.py \
        dataset/CalDins_Original.csv dataset/CalDins_Engineered.csv

The original file is never modified. The output keeps every original column
and adds Wind_U, Wind_V and Wind_Slope_Alignment (formulas in
ml-service/app/features.py, the single source of truth used by the API too).
"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "ml-service"))
from app.features import ENGINEERED, add_wind_features  # noqa: E402


def main(src: str, dst: str) -> None:
    df = pd.read_csv(src)
    out = add_wind_features(df)
    assert len(out) == len(df)
    assert out["Wind_U"].notna().all() and out["Wind_V"].notna().all()
    assert out["Wind_Slope_Alignment"].isna().sum() == (df["Aspect"] == -1).sum()
    out.to_csv(dst, index=False)
    print(f"wrote {dst}: {out.shape}; engineered columns {ENGINEERED}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
