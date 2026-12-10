"""FastAPI wrapper: open /docs (Swagger), click Authorize, then run POST /generate.

The endpoint starts the job in the background and returns at once; the finished slides arrive
in Telegram. Poll GET /status to see progress or errors.
"""
import secrets
import threading
from datetime import datetime, timezone
from typing import Literal, Optional

from fastapi import BackgroundTasks, Depends, FastAPI, HTTPException, Security
from fastapi.responses import RedirectResponse
from fastapi.security import APIKeyHeader

from . import config
from .main import run_pipeline

app = FastAPI(
    title="Instagram Content Agent",
    version="1.0",
    description="Generates an architecture carousel and sends it to Telegram. "
                "Click **Authorize** and paste your API_KEY, then run **POST /generate**.",
)
_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)
_lock = threading.Lock()
_state: dict = {"state": "idle", "started_at": None, "finished_at": None, "result": None, "error": None}


def require_key(key: Optional[str] = Security(_key_header)) -> None:
    if not config.API_KEY:  # fail closed: never run an unprotected endpoint
        raise HTTPException(status_code=503, detail="API_KEY is not configured on the server")
    if not key or not secrets.compare_digest(key.encode(), config.API_KEY.encode()):
        raise HTTPException(status_code=401, detail="Invalid or missing X-API-Key")


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _redact(text: str) -> str:
    for secret in (config.TELEGRAM_BOT_TOKEN, config.ANTHROPIC_API_KEY, config.GEMINI_API_KEY, config.API_KEY):
        if secret:
            text = text.replace(secret, "***")
    return text


def _run_job(**kwargs) -> None:
    try:
        result = run_pipeline(**kwargs)
        _state.update(state="done", result=result, error=None)
    except Exception as err:  # report any failure through /status
        _state.update(state="failed", result=None, error=_redact(f"{type(err).__name__}: {err}"))
    finally:
        _state["finished_at"] = _now()
        _lock.release()


@app.get("/", include_in_schema=False)
def root():
    return RedirectResponse("/docs")


@app.get("/health")
def health():
    """Unauthenticated, for hosting health checks."""
    return {"ok": True}


@app.post("/generate", status_code=202, dependencies=[Depends(require_key)])
def generate(
    background: BackgroundTasks,
    topic: Optional[str] = None,
    send_to_telegram: bool = True,
    review: bool = True,
    sample: bool = False,
    provider: Optional[Literal["anthropic", "gemini"]] = None,
):
    """Start generating today's post. Leave `topic` empty to use the scheduled topic.
    `provider` overrides LLM_PROVIDER for this run (handy for comparing Gemini and Claude)."""
    if not _lock.acquire(blocking=False):
        raise HTTPException(status_code=409, detail="A job is already running; check GET /status")
    _state.update(state="running", started_at=_now(), finished_at=None, result=None, error=None)
    background.add_task(_run_job, topic=topic, sample=sample, review=review, telegram=send_to_telegram,
                        provider=provider)
    return {"status": "started", "check": "/status"}


@app.get("/status", dependencies=[Depends(require_key)])
def status():
    """State of the latest job: idle, running, done or failed."""
    return _state
