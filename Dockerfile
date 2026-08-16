FROM node:22-bookworm-slim AS frontend-build

WORKDIR /app/frontend

COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci

COPY frontend ./
RUN npm run build

FROM ghcr.io/astral-sh/uv:python3.12-bookworm-slim

WORKDIR /app

COPY backend/pyproject.toml /app/backend/pyproject.toml
RUN uv sync --directory /app/backend --no-dev

COPY backend /app/backend
COPY --from=frontend-build /app/frontend/out /app/backend/static/site

EXPOSE 8000

CMD ["uv", "run", "--directory", "/app/backend", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
