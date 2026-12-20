import math

import numpy as np
import pandas as pd
import pytest

from app.features import E2_FEATURES, RAW_INPUT_FEATURES, add_wind_features, to_model_frame


def frame(wd, ws, aspect):
    return pd.DataFrame({"WD": [wd], "WS10m": [ws], "Aspect": [aspect]})


def test_wind_from_north_blows_south():
    out = add_wind_features(frame(360, 5.0, 0))
    assert out["Wind_U"].iloc[0] == pytest.approx(0, abs=1e-9)
    assert out["Wind_V"].iloc[0] == pytest.approx(-5.0)


def test_wind_from_west_blows_east():
    out = add_wind_features(frame(270, 4.0, 90))
    assert out["Wind_U"].iloc[0] == pytest.approx(4.0)
    assert out["Wind_V"].iloc[0] == pytest.approx(0, abs=1e-9)
    # wind travels east (90) and slope faces east (downslope 90) -> blowing downslope
    assert out["Wind_Slope_Alignment"].iloc[0] == pytest.approx(1.0)


def test_upslope_wind_gives_minus_one():
    # slope faces west (downslope 270); wind from west travels east = upslope
    out = add_wind_features(frame(270, 4.0, 270))
    assert out["Wind_Slope_Alignment"].iloc[0] == pytest.approx(-1.0)


def test_flat_aspect_is_nan():
    out = add_wind_features(frame(180, 3.0, -1))
    assert math.isnan(out["Wind_Slope_Alignment"].iloc[0])


def test_to_model_frame_columns():
    raw = pd.DataFrame([{f: 1.0 for f in RAW_INPUT_FEATURES}])
    assert list(to_model_frame(raw).columns) == E2_FEATURES


def test_missing_column_raises():
    with pytest.raises(ValueError):
        to_model_frame(pd.DataFrame([{"WD": 1.0}]))
