# Backend Agent Guide

This folder now contains the Part 2 FastAPI scaffold that serves both:

- static HTML from `/`
- API endpoints at `/api/*`

## Current Files

- `app/main.py`
  - FastAPI app entrypoint
  - Loads environment variables from project root `.env`
  - Exposes:
    - `GET /api/health`
    - `GET /api/hello`
    - `GET /` (returns `backend/static/index.html`)
- `static/index.html`
  - Simple smoke page proving static serving
  - Calls `/api/hello` from browser and renders returned JSON
- `pyproject.toml`
  - Python dependencies managed with `uv`

## Runtime Notes

- Container startup command runs:
  - `uv run --directory /app/backend uvicorn app.main:app --host 0.0.0.0 --port 8000`
- The model name is hardcoded for MVP in backend code:
  - `openai/gpt-oss-120b`

## Scope Boundaries (Current)

- No authentication logic yet
- No database layer yet
- No frontend build serving yet (static smoke page only)
