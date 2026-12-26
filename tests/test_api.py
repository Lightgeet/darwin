import json
import time

import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from api import main

SMALL = {"seed": 12, "population": 4, "generations": 2, "seconds": 1}


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "RUNS", tmp_path)
    with TestClient(main.app, base_url="http://localhost") as client:
        yield client


def test_stream_and_reopen(client):
    assert client.get("/api/health").json() == {"status": "ok", "training": False}
    with client.websocket_connect(
        "ws://localhost/api/train", headers={"origin": "http://localhost"}
    ) as ws:
        ws.send_json(SMALL)
        start = ws.receive_json()
        assert start["type"] == "started"
        events = [ws.receive_json(), ws.receive_json()]
        assert [e["type"] for e in events] == ["generation", "generation"]
        rows = [e["row"] for e in events]
        assert [r["generation"] for r in rows] == [1, 2]
        assert len(rows[0]["genome"]) == 134
        assert ws.receive_json() == {"type": "finished", "id": start["id"]}
    assert client.get("/api/runs").json() == [
        {"id": start["id"], "config": start["config"], "count": 2}
    ]
    assert client.get("/api/runs/" + start["id"]).json()["rows"] == rows


def test_cancel_and_limit(client):
    with client.websocket_connect("ws://localhost/api/train") as ws:
        ws.send_json({"generations": 100})
        assert ws.receive_json()["type"] == "started"
        with client.websocket_connect("ws://localhost/api/train") as other:
            other.send_json(SMALL)
            assert "already active" in other.receive_json()["message"]
        assert ws.receive_json()["type"] == "generation"
    for _ in range(100):
        if not main.SLOT.locked():
            break
        time.sleep(0.05)
    assert not main.SLOT.locked()
    assert 1 <= client.get("/api/runs").json()[0]["count"] < 100


def test_invalid_config_and_origin(client):
    with client.websocket_connect("ws://localhost/api/train") as ws:
        ws.send_json({"population": 10000})
        assert "population" in ws.receive_json()["message"]
    with (
        pytest.raises(WebSocketDisconnect),
        client.websocket_connect(
            "ws://localhost/api/train", headers={"origin": "https://example.com"}
        ),
    ):
        pass
    assert client.get("/api/runs/invalid").status_code == 404
    assert client.get("/api/runs/" + "a" * 32).status_code == 404
    assert client.get("http://example.com/api/runs").status_code == 400


def test_ignore_partial_write_and_non_run(tmp_path, client):
    key = "b" * 32
    path = tmp_path / key
    path.mkdir()
    (path / "config.json").write_text(json.dumps(SMALL))
    (path / "generations.jsonl").write_bytes(b'{"generation":1}\n{"generation"')
    (tmp_path / "benchmark").mkdir()
    assert client.get("/api/runs").json()[0]["count"] == 1
    assert client.get("/api/runs/" + key).json()["rows"] == [{"generation": 1}]
