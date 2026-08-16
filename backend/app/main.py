from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles

ROOT_DIR = Path(__file__).resolve().parents[2]
load_dotenv(ROOT_DIR / ".env")

STATIC_DIR = ROOT_DIR / "backend" / "static"
SITE_DIR = STATIC_DIR / "site"
SMOKE_INDEX_FILE = STATIC_DIR / "index.html"
MODEL_NAME = "openai/gpt-oss-120b"

app = FastAPI(title="PM MVP Backend")


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/hello")
def hello() -> dict[str, object]:
    return {
        "message": "Hello from FastAPI",
        "model": MODEL_NAME,
        "openrouterKeyConfigured": bool(os.getenv("OPENROUTER_API_KEY")),
    }


@app.get("/", response_class=HTMLResponse)
def index() -> str:
    if SITE_DIR.exists():
        return (SITE_DIR / "index.html").read_text(encoding="utf-8")
    return SMOKE_INDEX_FILE.read_text(encoding="utf-8")


if SITE_DIR.exists():
    app.mount("/", StaticFiles(directory=SITE_DIR, html=True), name="site")
