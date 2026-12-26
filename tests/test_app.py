import json

import pytest
from fastapi.testclient import TestClient

from trainer.app import app
from trainer.config import ConfigError, config_path, load_config
from trainer.mailer import SendError


@pytest.fixture()
def client():
    return TestClient(app)


def test_start_session_returns_length_exercises_with_int_answers(client):
    response = client.post("/api/session")

    assert response.status_code == 200
    data = response.json()
    config = load_config(config_path())
    assert data["length"] == config.session.length
    assert data["feedback_hold_correct"] == config.session.feedback_hold_correct
    assert data["feedback_hold_incorrect"] == config.session.feedback_hold_incorrect
    assert data["cat"] == {
        "ecstatic_min": config.cat.ecstatic_min,
        "happy_min": config.cat.happy_min,
        "neutral_min": config.cat.neutral_min,
        "sad_min": config.cat.sad_min,
        "crying_warmup_share": config.cat.crying_warmup_share,
    }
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


def test_session_in_fractions_mode_returns_fraction_exercises(client):
    response = client.post("/api/session?mode=fractions")

    assert response.status_code == 200
    data = response.json()
    config = load_config(config_path())
    assert data["length"] == config.session.fractions_length
    assert len(data["exercises"]) == config.session.fractions_length
    seen = set()
    for ex in data["exercises"]:
        assert isinstance(ex["answer"], str)  # дробный ответ — строкой
        a, op, b = ex["text"].split(" ")
        n1, d1 = map(int, a.split("/"))
        n2, d2 = map(int, b.split("/"))
        assert 2 <= d1 <= 12 and 2 <= d2 <= 12
        assert 1 <= n1 < d1 and 1 <= n2 < d2  # условия — правильные дроби
        key = (op, min((n1, d1), (n2, d2)), max((n1, d1), (n2, d2))) if op in ("+", "×") else (op, (n1, d1), (n2, d2))
        assert key not in seen  # повторов примеров нет
        seen.add(key)


def test_api_config_returns_start_mode(client):
    response = client.get("/api/config")

    assert response.status_code == 200
    config = load_config(config_path())
    assert response.json() == {"start_mode": config.start_mode}


def test_index_returns_html(client):
    response = client.get("/")

    assert response.status_code == 200
    assert "<html" in response.text.lower()


def test_favicon_is_served(client):
    response = client.get("/favicon.png")

    assert response.status_code == 200
    assert response.headers["content-type"] == "image/png"
    assert response.content.startswith(b"\x89PNG")


def test_cat_image_is_served(client):
    response = client.get("/cats/cat-line-mood-3-neutral.svg")

    assert response.status_code == 200
    assert response.headers["content-type"] == "image/svg+xml"
    assert b"<svg" in response.content


def test_cat_image_serves_all_15_assets(client):
    styles = ("line", "neon", "pixel")
    moods = ("1-ecstatic", "2-happy", "3-neutral", "4-sad", "5-crying")
    for style in styles:
        for mood in moods:
            response = client.get(f"/cats/cat-{style}-mood-{mood}.svg")
            assert response.status_code == 200, f"cat-{style}-mood-{mood}.svg"
            assert b"<svg" in response.content


def test_cat_image_rejects_unknown_name(client):
    response = client.get("/cats/cat-dragon-mood-9-fire.svg")

    assert response.status_code == 404


def test_startup_fails_fast_on_bad_config(tmp_path, monkeypatch):
    bad = tmp_path / "config.yaml"
    bad.write_text("session: {length: 10}\nlevels: {}\nactive_level: easy\n", encoding="utf-8")
    monkeypatch.setenv("TRAINER_CONFIG_PATH", str(bad))

    with pytest.raises(ConfigError):
        load_config(config_path())


EMAIL_CONFIG = """
smtp:
  host: smtp.example.com
  port: 465
  user: parent@example.com
  password: app-password
  sender: parent@example.com
  use_ssl: true
recipients:
  - papa@example.com
  - mama@example.com
"""

VALID_PAYLOAD = {
    "name": "Ваня",
    "mode": "multiplication",
    "details": [
        {"text": "7 × 8", "answered": 54, "expected": 56, "ok": False},
        {"text": "6 × 7", "answered": 42, "expected": 42, "ok": True},
    ],
}


@pytest.fixture()
def email_config_file(tmp_path):
    path = tmp_path / "email-config.yaml"
    path.write_text(EMAIL_CONFIG, encoding="utf-8")
    return str(path)


def test_results_sent(client, email_config_file, monkeypatch):
    monkeypatch.setenv("TRAINER_EMAIL_CONFIG_PATH", email_config_file)
    captured = {}

    def fake_send(config, subject, text, html_body):
        captured["recipients"] = config.recipients
        captured["subject"] = subject
        captured["text"] = text
        captured["html"] = html_body

    monkeypatch.setattr("trainer.app.send_results_email", fake_send)

    response = client.post("/api/results", json=VALID_PAYLOAD)

    assert response.status_code == 200
    assert response.json() == {"status": "sent"}
    assert captured["recipients"] == ("papa@example.com", "mama@example.com")
    assert captured["subject"] == "Результаты тренажёра — Ваня"
    assert "Итог: 1 из 2 верно" in captured["text"]
    assert "1) 7 × 8 — ответ: 54, правильно: 56 — неверно" in captured["text"]
    assert "<table" in captured["html"]
    assert "Итог: 1 из 2 верно" in captured["html"]


def test_results_not_configured_without_email_config(client, tmp_path, monkeypatch):
    monkeypatch.setenv("TRAINER_EMAIL_CONFIG_PATH", str(tmp_path / "absent.yaml"))

    response = client.post("/api/results", json=VALID_PAYLOAD)

    assert response.status_code == 503
    assert "не настроена" in response.json()["detail"]


def test_results_not_configured_with_empty_recipients(client, tmp_path, monkeypatch):
    path = tmp_path / "email-config.yaml"
    path.write_text(EMAIL_CONFIG.replace("  - papa@example.com\n  - mama@example.com\n", ""), encoding="utf-8")
    monkeypatch.setenv("TRAINER_EMAIL_CONFIG_PATH", str(path))

    response = client.post("/api/results", json=VALID_PAYLOAD)

    assert response.status_code == 503
    assert "не настроена" in response.json()["detail"]


def test_results_rejects_empty_name(client, email_config_file, monkeypatch):
    monkeypatch.setenv("TRAINER_EMAIL_CONFIG_PATH", email_config_file)

    response = client.post("/api/results", json={**VALID_PAYLOAD, "name": ""})

    assert response.status_code == 422


def test_results_rejects_bad_payload(client):
    response = client.post("/api/results", json={"name": "Ваня", "details": "nope"})

    assert response.status_code == 422


def test_results_rejects_unknown_mode(client):
    response = client.post("/api/results", json={**VALID_PAYLOAD, "mode": "division"})

    assert response.status_code == 422


def test_results_smtp_failure(client, email_config_file, monkeypatch):
    monkeypatch.setenv("TRAINER_EMAIL_CONFIG_PATH", email_config_file)

    def broken_send(config, subject, text, html_body):
        raise SendError("Не удалось отправить письмо: connection refused")

    monkeypatch.setattr("trainer.app.send_results_email", broken_send)

    response = client.post("/api/results", json=VALID_PAYLOAD)

    assert response.status_code == 502
    assert "Не удалось отправить письмо" in response.json()["detail"]


def test_results_broken_email_config(client, tmp_path, monkeypatch):
    path = tmp_path / "email-config.yaml"
    path.write_text("smtp: [unclosed", encoding="utf-8")
    monkeypatch.setenv("TRAINER_EMAIL_CONFIG_PATH", str(path))

    response = client.post("/api/results", json=VALID_PAYLOAD)

    assert response.status_code == 500
    assert "не является корректным YAML" in response.json()["detail"]
