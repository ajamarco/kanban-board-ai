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
    - `GET /api/board/{username}`
    - `PUT /api/board/{username}`
    - `POST /api/ai/connect`
    - `GET /` (serves exported frontend when available)
  - Mounts static export from `backend/static/site` when present
- `app/ai_client.py`
  - OpenRouter request integration
  - Hardcodes model `openai/gpt-oss-120b`
  - Formats provider request payload and validates provider response
- `app/kanban_db.py`
  - SQLite initialization and schema creation
  - Seed logic for default user/board/columns/cards
  - Board read and replace operations
- `tests/test_db.py`
  - Verifies DB file and schema table creation
- `tests/test_api.py`
  - Verifies board read/update routes, validation failures, and smoke flow
- `tests/conftest.py`
  - Ensures backend package imports resolve during pytest runs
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
- Frontend login remains frontend-only (no backend auth/session checks yet)
