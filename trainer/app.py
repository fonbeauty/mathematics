"""FastAPI-приложение тренажёра."""

from pathlib import Path
from typing import Literal

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse

from trainer.config import config_path, load_config
from trainer.generator import generate_fast_session, generate_session, generate_table_session

STATIC_DIR = Path(__file__).parent / "static"


@asynccontextmanager
async def lifespan(_: FastAPI):
    load_config(config_path())  # fail-fast: невалидный конфиг роняет старт
    yield


app = FastAPI(title="Math Trainer", lifespan=lifespan)


def get_config():
    return load_config(config_path())


@app.post("/api/session")
def start_session(mode: Literal["multiplication", "fast"] | None = None) -> JSONResponse:
    config = get_config()
    if mode == "multiplication":
        exercises = generate_table_session(config)
        length = config.session.table_length
    elif mode == "fast":
        exercises = generate_fast_session(config)
        length = config.session.fast_length
    else:
        exercises = generate_session(config)
        length = config.session.length
    return JSONResponse(
        {
            "length": length,
            "exercises": [
                {"text": ex.text, "answer": ex.answer} for ex in exercises
            ],
        }
    )


@app.get("/")
def index() -> HTMLResponse:
    return HTMLResponse((STATIC_DIR / "index.html").read_text(encoding="utf-8"))


@app.get("/favicon.png")
def favicon() -> FileResponse:
    return FileResponse(STATIC_DIR / "favicon.png", media_type="image/png")
