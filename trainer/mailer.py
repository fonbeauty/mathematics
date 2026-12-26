"""Сборка и отправка письма с результатами сессии."""

import html
import smtplib
from email.message import EmailMessage

from trainer.email_config import EmailConfig

MODE_LABELS = {
    "": "Основной режим",
    "multiplication": "Таблица умножения",
    "fast": "Устный счёт",
    "fractions": "Дроби",
}

SMTP_TIMEOUT_SECONDS = 30
CORRECT_COLOR = "#27ae60"
WRONG_COLOR = "#e74c3c"
PARTIAL_COLOR = "#f1c40f"


class SendError(Exception):
    """Ошибка отправки письма через SMTP."""


def build_email_text(name: str, mode: str | None, details: list[dict]) -> str:
    """Итог письма считается из раскладки, а не берётся из payload как истина."""
    label = MODE_LABELS.get(mode or "", "Основной режим")
    correct = sum(1 for d in details if d["ok"])
    lines = [f"{name} — {label}", f"Итог: {correct} из {len(details)} верно", ""]
    for number, d in enumerate(details, start=1):
        if d["ok"] and d.get("partial"):
            verdict = "частично верно"
        elif d["ok"]:
            verdict = "верно"
        else:
            verdict = "неверно"
        lines.append(
            f"{number}) {d['text']} — ответ: {d['answered']}, "
            f"правильно: {d['expected']} — {verdict}"
        )
    return "\n".join(lines)


def build_email_html(name: str, mode: str | None, details: list[dict]) -> str:
    """Раскладка таблицей; верные строки зелёным, частично верные жёлтым, ошибочные красным."""
    label = MODE_LABELS.get(mode or "", "Основной режим")
    correct = sum(1 for d in details if d["ok"])
    e = html.escape
    rows = []
    for number, d in enumerate(details, start=1):
        if d["ok"] and d.get("partial"):
            color = PARTIAL_COLOR
            verdict = "частично верно"
        elif d["ok"]:
            color = CORRECT_COLOR
            verdict = "верно"
        else:
            color = WRONG_COLOR
            verdict = "неверно"
        rows.append(
            f'<tr style="color:{color};">'
            f'<td style="padding:6px 14px 6px 0;">{number})</td>'
            f'<td style="padding:6px 14px;">{e(d["text"])}</td>'
            f'<td style="padding:6px 14px;">ответ: {e(str(d["answered"]))}</td>'
            f'<td style="padding:6px 14px;">правильно: {e(str(d["expected"]))}</td>'
            f'<td style="padding:6px 0 6px 14px;">{verdict}</td>'
            "</tr>"
        )
    return (
        '<div style="font-family:Arial,sans-serif;font-size:16px;color:#2c3e50;">'
        f"<p>{e(name)} — {e(label)}</p>"
        f'<p style="font-size:20px;font-weight:bold;">Итог: {correct} из {len(details)} верно</p>'
        '<table style="border-collapse:collapse;">'
        + "".join(rows)
        + "</table></div>"
    )


def build_subject(name: str) -> str:
    return f"Результаты тренажёра — {name}"


def send_results_email(config: EmailConfig, subject: str, text: str, html_body: str) -> None:
    message = EmailMessage()
    message["From"] = config.smtp.sender
    message["To"] = ", ".join(config.recipients)
    message["Subject"] = subject
    message.set_content(text)
    message.add_alternative(html_body, subtype="html")

    try:
        if config.smtp.use_ssl:
            with smtplib.SMTP_SSL(
                config.smtp.host, config.smtp.port, timeout=SMTP_TIMEOUT_SECONDS
            ) as server:
                server.login(config.smtp.user, config.smtp.password)
                server.send_message(message)
        else:
            with smtplib.SMTP(
                config.smtp.host, config.smtp.port, timeout=SMTP_TIMEOUT_SECONDS
            ) as server:
                server.starttls()
                server.login(config.smtp.user, config.smtp.password)
                server.send_message(message)
    except (smtplib.SMTPException, OSError) as e:
        raise SendError(f"Не удалось отправить письмо: {e}") from e
