from __future__ import annotations

import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    db_path = tmp_path / "pm-api-test.sqlite3"
    monkeypatch.setenv("PM_DB_PATH", str(db_path))

    with TestClient(app) as api_client:
        yield api_client


def test_get_board_for_user_returns_seeded_shape(client: TestClient) -> None:
    response = client.get("/api/board/user")

    assert response.status_code == 200
    payload = response.json()

    assert len(payload["columns"]) == 5
    assert "cards" in payload
    assert payload["columns"][0]["id"].startswith("col-")


def test_put_board_persists_changes(client: TestClient) -> None:
    read_response = client.get("/api/board/user")
    board = read_response.json()

    board["columns"][0]["title"] = "Inbox"
    board["cards"]["card-1"]["title"] = "Updated title"

    put_response = client.put("/api/board/user", json=board)
    assert put_response.status_code == 200

    updated = client.get("/api/board/user").json()

    assert updated["columns"][0]["title"] == "Inbox"
    assert updated["cards"]["card-1"]["title"] == "Updated title"


def test_put_board_rejects_invalid_payload(client: TestClient) -> None:
    invalid_board = {
        "columns": [
            {"id": "col-backlog", "title": "Backlog", "cardIds": ["card-missing"]}
        ],
        "cards": {},
    }

    response = client.put("/api/board/user", json=invalid_board)

    assert response.status_code == 422


def test_board_happy_path_smoke_for_named_user(client: TestClient) -> None:
    read_before = client.get("/api/board/alice")
    assert read_before.status_code == 200

    board = read_before.json()
    board["columns"][1]["title"] = "Discovery Updated"

    write_response = client.put("/api/board/alice", json=board)
    assert write_response.status_code == 200

    read_after = client.get("/api/board/alice")
    assert read_after.status_code == 200
    assert read_after.json()["columns"][1]["title"] == "Discovery Updated"


def test_ai_connect_rejects_missing_api_key(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)

    response = client.post("/api/ai/connect", json={"message": "2+2"})

    assert response.status_code == 500
    assert response.json() == {"detail": "OPENROUTER_API_KEY is not configured."}


@pytest.mark.skipif(
    not os.getenv("OPENROUTER_API_KEY"),
    reason="OPENROUTER_API_KEY is not set; skipping live OpenRouter smoke test.",
)
def test_ai_connect_live_smoke_returns_reply(client: TestClient) -> None:
    response = client.post("/api/ai/connect", json={"message": "2+2"})

    assert response.status_code == 200, response.text
    payload = response.json()

    assert isinstance(payload.get("reply"), str)
    assert payload["reply"].strip()
    assert payload["metadata"]["provider"] == "openrouter"
    assert payload["metadata"]["model"] == "openai/gpt-oss-120b"
