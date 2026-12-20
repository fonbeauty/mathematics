import json

import pytest
from fastapi.testclient import TestClient

from trainer.app import app
from trainer.config import ConfigError, config_path, load_config


@pytest.fixture()
def client():
    return TestClient(app)


def test_start_session_returns_length_exercises_with_int_answers(client):
    response = client.post("/api/session")

    assert response.status_code == 200
    data = response.json()
    config = load_config(config_path())
    assert data["length"] == config.session.length
    assert len(data["exercises"]) == config.session.length
    for ex in data["exercises"]:
        assert isinstance(ex["text"], str) and ex["text"]
        assert isinstance(ex["answer"], int)


def test_index_returns_html(client):
    response = client.get("/")

    assert response.status_code == 200
    assert "<html" in response.text.lower()


def test_favicon_is_served(client):
    response = client.get("/favicon.png")

    assert response.status_code == 200
    assert response.headers["content-type"] == "image/png"
    assert response.content.startswith(b"\x89PNG")


def test_startup_fails_fast_on_bad_config(tmp_path, monkeypatch):
    bad = tmp_path / "config.yaml"
    bad.write_text("session: {length: 10}\nlevels: {}\nactive_level: easy\n", encoding="utf-8")
    monkeypatch.setenv("TRAINER_CONFIG_PATH", str(bad))

    with pytest.raises(ConfigError):
        load_config(config_path())
