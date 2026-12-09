import pytest
from fastapi.testclient import TestClient

from app import api, config


@pytest.fixture
def client(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "API_KEY", "secret-key")
    monkeypatch.setattr(config, "OUTPUT_DIR", str(tmp_path))
    return TestClient(api.app)


H = {"X-API-Key": "secret-key"}


def test_health_is_open(client):
    assert client.get("/health").json() == {"ok": True}


def test_requires_key(client):
    assert client.post("/generate").status_code == 401
    assert client.post("/generate", headers={"X-API-Key": "wrong"}).status_code == 401
    assert client.get("/status").status_code == 401


def test_fails_closed_without_server_key(client, monkeypatch):
    monkeypatch.setattr(config, "API_KEY", "")
    assert client.post("/generate", headers=H).status_code == 503


def test_sample_job_runs(client):
    r = client.post("/generate", params={"sample": True, "send_to_telegram": False}, headers=H)
    assert r.status_code == 202
    s = client.get("/status", headers=H).json()
    assert s["state"] == "done" and s["result"]["slides"] == 6


def test_job_failure_is_reported_and_redacted(client, monkeypatch):
    monkeypatch.setattr(config, "TELEGRAM_BOT_TOKEN", "tok123")
    monkeypatch.setattr(config, "TELEGRAM_CHAT_ID", "1")

    def boom(*a, **k):
        raise RuntimeError("failed calling https://api.telegram.org/bottok123/send")

    monkeypatch.setattr("app.telegram_client.send_post", boom)
    client.post("/generate", params={"sample": True}, headers=H)
    s = client.get("/status", headers=H).json()
    assert s["state"] == "failed" and "tok123" not in s["error"]
    # lock was released, so another job can start
    assert client.post("/generate", params={"sample": True, "send_to_telegram": False}, headers=H).status_code == 202
