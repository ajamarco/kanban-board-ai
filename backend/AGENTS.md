# Backend Agent Guide

This folder now contains the FastAPI scaffold that serves both:

- static HTML from `/`
- API endpoints at `/api/*`

## Current Files

- `app/main.py`
  - FastAPI app entrypoint
  - Loads environment variables from project root `.env`
  - Exposes:
    - `GET /api/health`
    - `GET /api/hello`
    - `GET /` (serves exported frontend when available)
  - Mounts static export from `backend/static/site` when present
- `static/index.html`
  - Fallback smoke page used when static export is not present
  - Calls `/api/hello` from browser and renders returned JSON
- `static/site/`
  - Built Next.js static export copied into the image during Docker build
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
