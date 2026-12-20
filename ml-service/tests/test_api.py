import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.features import RAW_INPUT_FEATURES
from app.main import app

client = TestClient(app)
CARD = json.loads((Path(__file__).resolve().parents[1] / "models" / "model_card.json").read_text())


def sample_inputs():
    med = CARD["train_medians"]
    inputs = {f: med[f] for f in RAW_INPUT_FEATURES if f in med}
    inputs.update({"WD": 45.0, "WS10m": 6.0, "Aspect": 200.0})
    return inputs


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_predict_returns_probability_and_engineered_features():
    r = client.post("/predict", json={"inputs": sample_inputs()})
    assert r.status_code == 200
    body = r.json()
    assert 0.0 <= body["probability_damage"] <= 1.0
    assert body["predicted_class"] in (0, 1)
    assert set(body["engineered_features"]) == {"Wind_U", "Wind_V", "Wind_Slope_Alignment"}
    assert len(body["top_contributions"]) == 8


def test_flat_terrain_and_missing_pftk9_are_accepted():
    inputs = sample_inputs()
    inputs.update({"Aspect": -1, "PFTk9": None})
    r = client.post("/predict", json={"inputs": inputs, "explain": False})
    assert r.status_code == 200
    assert r.json()["engineered_features"]["Wind_Slope_Alignment"] is None


@pytest.mark.parametrize("field,value", [("WD", 400), ("WS10m", -1), ("Aspect", 500)])
def test_out_of_range_rejected(field, value):
    inputs = sample_inputs()
    inputs[field] = value
    assert client.post("/predict", json={"inputs": inputs}).status_code == 422


def test_missing_feature_rejected():
    inputs = sample_inputs()
    inputs.pop("CBFR")
    assert client.post("/predict", json={"inputs": inputs}).status_code == 422


def test_internal_token_enforced(monkeypatch):
    monkeypatch.setenv("ML_SERVICE_TOKEN", "secret")
    assert client.post("/predict", json={"inputs": sample_inputs()}).status_code == 401
    ok = client.post("/predict", json={"inputs": sample_inputs()},
                     headers={"X-Internal-Token": "secret"})
    assert ok.status_code == 200
