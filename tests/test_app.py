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


def test_session_in_multiplication_mode_returns_table_exercises(client):
    response = client.post("/api/session?mode=multiplication")

    assert response.status_code == 200
    data = response.json()
    config = load_config(config_path())
    assert data["length"] == config.session.table_length
    assert len(data["exercises"]) == config.session.table_length
    seen_pairs = set()
    for ex in data["exercises"]:
        a, op, b = ex["text"].split(" ")
        assert op == "×"
        assert 2 <= int(a) <= 9 and 2 <= int(b) <= 9
        assert ex["answer"] == int(a) * int(b)
        pair = frozenset((int(a), int(b)))
        assert pair not in seen_pairs  # пары множителей не повторяются
        seen_pairs.add(pair)


def test_session_in_fast_mode_returns_fast_exercises(client):
    response = client.post("/api/session?mode=fast")

    assert response.status_code == 200
    data = response.json()
    config = load_config(config_path())
    assert data["length"] == config.session.fast_length
    assert len(data["exercises"]) == config.session.fast_length
    ops = set()
    for ex in data["exercises"]:
        assert isinstance(ex["answer"], int)
        a, op, b = ex["text"].split(" ")
        a, b = int(a), int(b)
        ops.add(op)
        if op == "+":
            assert 0 <= a <= config.session.fast_addsub_max and 0 <= b <= config.session.fast_addsub_max
        elif op == "-":
            assert 0 <= b <= a <= config.session.fast_addsub_max
        elif op == "×":
            assert 0 <= a <= 12 and 0 <= b <= 12
        else:
            assert 1 <= b <= 10 and 0 <= a <= 120 and ex["answer"] == a // b
    assert ops == {"+", "-", "×", "÷"}


def test_session_rejects_unknown_mode(client):
    response = client.post("/api/session?mode=division")

    assert response.status_code == 422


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
