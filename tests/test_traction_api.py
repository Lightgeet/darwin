import json

import pytest
from fastapi.testclient import TestClient

from api.main import app
from api.traction import STUDY


@pytest.mark.parametrize("mu", [0.75, 1.15, 1.55])
def test_replay_in_study_order(mu):
    study = json.loads(STUDY.read_text())
    with TestClient(app, base_url="http://localhost") as client:
        res = client.get("/api/traction/301", params={"friction": mu})
        assert res.status_code == 200
        pair = res.json()
        assert len(pair) == 2
        for weight, replay in zip([0, 0.5], pair, strict=True):
            run = next(
                r
                for r in study["runs"]
                if r["seed"] == 301 and r["slip_weight"] == weight
            )
            trial = next(t for t in run["surfaces"] if t["friction"] == mu)
            assert len(replay["frames"]) == 1 + round(replay["fps"] * trial["seconds"])
            assert replay["frames"][-1][0] == pytest.approx(trial["distance"], abs=1e-5)


def test_no_off_protocol_replays():
    with TestClient(app, base_url="http://localhost") as client:
        assert client.get("/api/traction/999").status_code == 404
        assert client.get("/api/traction/301?friction=1.22").status_code == 404


def test_reject_different_trajectory(tmp_path, monkeypatch):
    data = json.loads(STUDY.read_text())
    for row in data["runs"]:
        for surface in row["surfaces"]:
            surface["motion"]["slip_speed"] = 1234
    test_file = tmp_path / "mismatch.json"
    test_file.write_text(json.dumps(data))
    monkeypatch.setattr("api.traction.STUDY", test_file)
    with TestClient(app, base_url="http://localhost") as client:
        assert client.get("/api/traction/301").status_code == 409
