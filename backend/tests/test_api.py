from __future__ import annotations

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
