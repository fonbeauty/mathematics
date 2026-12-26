"""FastAPI-приложение тренажёра."""

from pathlib import Path
from typing import Literal

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from pydantic import BaseModel, Field

from trainer.config import ConfigError, config_path, load_config
from trainer.email_config import email_config_path, load_email_config
from trainer.generator import (
    generate_fast_session,
    generate_fractions_session,
    generate_session,
    generate_table_session,
)
from trainer.mailer import SendError, build_email_html, build_email_text, build_subject, send_results_email

STATIC_DIR = Path(__file__).parent / "static"

CAT_STYLES = ("line", "neon", "pixel")
CAT_MOODS = ("ecstatic", "happy", "neutral", "sad", "crying")
CAT_FILENAMES = frozenset(
    f"cat-{style}-mood-{number}-{mood}.svg"
    for style in CAT_STYLES
    for number, mood in enumerate(CAT_MOODS, start=1)
)


class ResultDetail(BaseModel):
    text: str
    answered: int | str
    expected: int | str
    ok: bool
    partial: bool = False


class ResultsPayload(BaseModel):
    name: str = Field(min_length=1)
    mode: Literal["multiplication", "fast", "fractions"] | None = None
    details: list[ResultDetail]


@asynccontextmanager
async def lifespan(_: FastAPI):
    load_config(config_path())  # fail-fast: невалидный конфиг роняет старт
    yield


app = FastAPI(title="Math Trainer", lifespan=lifespan)


def get_config():
    return load_config(config_path())


@app.post("/api/session")
def start_session(mode: Literal["multiplication", "fast", "fractions"] | None = None) -> JSONResponse:
    config = get_config()
    if mode == "multiplication":
        exercises = generate_table_session(config)
        length = config.session.table_length
    elif mode == "fast":
        exercises = generate_fast_session(config)
        length = config.session.fast_length
    elif mode == "fractions":
        exercises = generate_fractions_session(config)
        length = config.session.fractions_length
    else:
        exercises = generate_session(config)
        length = config.session.length
    return JSONResponse(
        {
            "length": length,
            "feedback_hold_correct": config.session.feedback_hold_correct,
            "feedback_hold_incorrect": config.session.feedback_hold_incorrect,
            "cat": {
                "ecstatic_min": config.cat.ecstatic_min,
                "happy_min": config.cat.happy_min,
                "neutral_min": config.cat.neutral_min,
                "sad_min": config.cat.sad_min,
                "crying_warmup_share": config.cat.crying_warmup_share,
            },
            "exercises": [
                {"text": ex.text, "answer": ex.answer} for ex in exercises
            ],
        }
    )


@app.get("/api/config")
def get_public_config() -> JSONResponse:
    config = get_config()
    return JSONResponse({"start_mode": config.start_mode})


@app.post("/api/results")
def send_results(payload: ResultsPayload) -> JSONResponse:
    try:
        email_config = load_email_config(email_config_path())
    except ConfigError as e:
        return JSONResponse({"detail": str(e)}, status_code=500)
    if email_config is None:
        return JSONResponse(
            {"detail": "Отправка результатов не настроена"}, status_code=503
        )

    name = payload.name.strip()
    details = [d.model_dump() for d in payload.details]
    text = build_email_text(name, payload.mode, details)
    html_body = build_email_html(name, payload.mode, details)
    try:
        send_results_email(email_config, build_subject(name), text, html_body)
    except SendError as e:
        return JSONResponse({"detail": str(e)}, status_code=502)
    return JSONResponse({"status": "sent"})


@app.get("/")
def index() -> HTMLResponse:
    return HTMLResponse((STATIC_DIR / "index.html").read_text(encoding="utf-8"))


@app.get("/favicon.png")
def favicon() -> FileResponse:
    return FileResponse(STATIC_DIR / "favicon.png", media_type="image/png")


@app.get("/cats/{name}.svg")
def cat_image(name: str) -> FileResponse:
    filename = f"{name}.svg"
    if filename not in CAT_FILENAMES:
        return JSONResponse({"detail": "Котик не найден"}, status_code=404)
    return FileResponse(STATIC_DIR / "cats" / filename, media_type="image/svg+xml")
