import pytest

from trainer import mailer
from trainer.email_config import EmailConfig, SmtpConfig
from trainer.mailer import (
    CORRECT_COLOR,
    PARTIAL_COLOR,
    WRONG_COLOR,
    SendError,
    build_email_html,
    build_email_text,
    build_subject,
    send_results_email,
)


def make_config(use_ssl=True):
    smtp = SmtpConfig(
        host="smtp.example.com",
        port=465,
        user="parent@example.com",
        password="secret",
        sender="parent@example.com",
        use_ssl=use_ssl,
    )
    return EmailConfig(smtp=smtp, recipients=("papa@example.com", "mama@example.com"))


DETAILS = [
    {"text": "7 × 8", "answered": 54, "expected": 56, "ok": False},
    {"text": "6 × 7", "answered": 42, "expected": 42, "ok": True},
]


def test_build_text_includes_name_mode_score_details():
    text = build_email_text("Ваня", "multiplication", DETAILS)

    assert "Ваня" in text
    assert "Таблица умножения" in text
    assert "Итог: 1 из 2 верно" in text
    assert "1) 7 × 8 — ответ: 54, правильно: 56 — неверно" in text
    assert "2) 6 × 7 — ответ: 42, правильно: 42 — верно" in text


def test_build_text_main_mode_label():
    text = build_email_text("Ваня", None, DETAILS)

    assert "Основной режим" in text


def test_build_text_score_counted_from_details():
    all_wrong = [{"text": "3 + 4", "answered": 10, "expected": 7, "ok": False}]
    text = build_email_text("Маша", "fast", all_wrong)

    assert "Итог: 0 из 1 верно" in text


def test_build_subject():
    assert build_subject("Ваня") == "Результаты тренажёра — Ваня"


def test_build_html_table_colors_and_summary():
    html_body = build_email_html("Ваня", "fast", DETAILS)

    assert "<table" in html_body
    assert "Ваня — Устный счёт" in html_body
    assert "Итог: 1 из 2 верно" in html_body
    # ошибочный пример — красная строка, верный — зелёная
    red_row_index = html_body.index(f'<tr style="color:{WRONG_COLOR};">')
    green_row_index = html_body.index(f'<tr style="color:{CORRECT_COLOR};">')
    wrong_index = html_body.index("7 × 8")
    correct_index = html_body.index("6 × 7")
    assert red_row_index < wrong_index < green_row_index < correct_index
    assert "54" in html_body and "56" in html_body and "неверно" in html_body
    assert "42" in html_body and "верно" in html_body


def test_build_html_escapes_client_data():
    details = [{"text": "2 < 3", "answered": 1, "expected": 2, "ok": True}]
    html_body = build_email_html('<b>Ваня</b> & <script>', None, details)

    assert "<script>" not in html_body
    assert "&lt;b&gt;Ваня&lt;/b&gt; &amp; &lt;script&gt;" in html_body
    assert "2 &lt; 3" in html_body


FRACTIONS_DETAILS = [
    {"text": "1/2 + 1/4", "answered": "6/8", "expected": "3/4", "ok": True, "partial": True},
    {"text": "1/2 ÷ 1/4", "answered": "2", "expected": "2", "ok": True},
    {"text": "1/2 + 3/4", "answered": "5/6", "expected": "1 1/4", "ok": False},
]


def test_build_fractions_text_partial_counts_as_correct():
    text = build_email_text("Ваня", "fractions", FRACTIONS_DETAILS)

    assert "Дроби" in text
    assert "Итог: 2 из 3 верно" in text  # частично верное посчитано как верное
    assert "1) 1/2 + 1/4 — ответ: 6/8, правильно: 3/4 — частично верно" in text
    assert "2) 1/2 ÷ 1/4 — ответ: 2, правильно: 2 — верно" in text
    assert "3) 1/2 + 3/4 — ответ: 5/6, правильно: 1 1/4 — неверно" in text


def test_build_fractions_html_partial_row_yellow():
    html_body = build_email_html("Ваня", "fractions", FRACTIONS_DETAILS)

    assert "Ваня — Дроби" in html_body
    assert "Итог: 2 из 3 верно" in html_body
    # частично верная строка жёлтая, между зелёной и красной
    yellow_row_index = html_body.index(f'<tr style="color:{PARTIAL_COLOR};">')
    green_row_index = html_body.index(f'<tr style="color:{CORRECT_COLOR};">')
    red_row_index = html_body.index(f'<tr style="color:{WRONG_COLOR};">')
    assert "6/8" in html_body and "1 1/4" in html_body
    assert "частично верно" in html_body
    assert yellow_row_index < green_row_index < red_row_index


class FakeServerBase:
    instances = []

    def __init__(self, host, port, timeout=None):
        self.host = host
        self.port = port
        self.timeout = timeout
        self.events = []
        type(self).instances.append(self)

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def login(self, user, password):
        self.events.append(("login", user, password))

    def send_message(self, message):
        self.events.append(("send", message))


class FakeSslServer(FakeServerBase):
    pass


class FakePlainServer(FakeServerBase):
    def starttls(self):
        self.events.append("starttls")


@pytest.fixture(autouse=True)
def reset_fake_instances():
    FakeServerBase.instances = []


def sent_messages(server):
    return [event[1] for event in server.events if event[0] == "send"]


def test_send_ssl_branch_all_recipients(monkeypatch):
    monkeypatch.setattr(mailer.smtplib, "SMTP_SSL", FakeSslServer)

    send_results_email(make_config(use_ssl=True), "Тема", "Текст письма", "<p>Нарядная таблица</p>")

    (server,) = FakeSslServer.instances
    assert (server.host, server.port, server.timeout) == ("smtp.example.com", 465, 30)
    assert ("login", "parent@example.com", "secret") in server.events
    (message,) = sent_messages(server)
    assert message["Subject"] == "Тема"
    assert message["From"] == "parent@example.com"
    assert message["To"] == "papa@example.com, mama@example.com"
    # multipart/alternative: текст запасной, HTML основное тело
    plain_part, html_part = message.iter_parts()
    assert plain_part.get_content_type() == "text/plain"
    assert plain_part.get_content().strip() == "Текст письма"
    assert html_part.get_content_type() == "text/html"
    assert html_part.get_content().strip() == "<p>Нарядная таблица</p>"
    assert "starttls" not in server.events


def test_send_starttls_branch(monkeypatch):
    monkeypatch.setattr(mailer.smtplib, "SMTP", FakePlainServer)

    send_results_email(make_config(use_ssl=False), "Тема", "Текст письма", "<p>x</p>")

    (server,) = FakePlainServer.instances
    assert (server.host, server.port, server.timeout) == ("smtp.example.com", 465, 30)
    kinds = [event if isinstance(event, str) else event[0] for event in server.events]
    assert kinds == ["starttls", "login", "send"]


@pytest.mark.parametrize("use_ssl", [True, False])
def test_send_error_wrapped(monkeypatch, use_ssl):
    class BrokenServer:
        def __init__(self, *args, **kwargs):
            raise ConnectionRefusedError("refused")

    monkeypatch.setattr(
        mailer.smtplib, "SMTP_SSL" if use_ssl else "SMTP", BrokenServer
    )

    with pytest.raises(SendError):
        send_results_email(make_config(use_ssl=use_ssl), "Тема", "Текст письма", "<p>x</p>")
