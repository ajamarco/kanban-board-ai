from __future__ import annotations

import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import app.main as main_module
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


def test_ai_board_no_update_returns_message_and_keeps_board(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key")
    captured_prompt: dict[str, str] = {}

    def fake_request_completion(message: str, api_key: str, timeout_seconds: float = 20.0):
        captured_prompt["message"] = message
        assert api_key == "test-key"
        assert timeout_seconds == 20.0
        return {
            "reply": '{"assistantMessage":"No board changes needed.","boardUpdate":null}',
            "id": "resp-1",
            "providerModel": "openai/gpt-oss-120b",
            "usage": {"total_tokens": 10},
        }

    monkeypatch.setattr(main_module, "request_completion", fake_request_completion)

    board_before = client.get("/api/board/user").json()

    response = client.post(
        "/api/ai/board/user",
        json={
            "message": "What should I do next?",
            "history": [
                {"role": "user", "content": "Help me prioritize."},
                {"role": "assistant", "content": "Share your current board."},
            ],
        },
    )

    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["assistantMessage"] == "No board changes needed."
    assert payload["boardUpdate"] is None
    assert payload["board"] == board_before
    assert payload["metadata"]["provider"] == "openrouter"

    board_after = client.get("/api/board/user").json()
    assert board_after == board_before

    prompt = captured_prompt["message"]
    assert '"userMessage":"What should I do next?"' in prompt
    assert '"conversationHistory"' in prompt
    assert '"columns"' in prompt


def test_ai_board_valid_update_applies_and_persists(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key")

    def fake_request_completion(_message: str, _api_key: str, timeout_seconds: float = 20.0):
        assert timeout_seconds == 20.0
        return {
            "reply": (
                '{"assistantMessage":"Created a new card.","boardUpdate":'
                '{"operations":[{"op":"create_card","cardId":"card-99","title":"New AI card",'
                '"details":"Created by AI.","toColumnId":"col-backlog"}]}}'
            ),
            "id": "resp-2",
            "providerModel": "openai/gpt-oss-120b",
            "usage": {"total_tokens": 20},
        }

    monkeypatch.setattr(main_module, "request_completion", fake_request_completion)

    response = client.post(
        "/api/ai/board/user",
        json={"message": "Create a backlog card for release checklist.", "history": []},
    )

    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["assistantMessage"] == "Created a new card."
    assert payload["boardUpdate"]["operations"][0]["op"] == "create_card"
    assert payload["board"]["cards"]["card-99"]["title"] == "New AI card"

    persisted = client.get("/api/board/user").json()
    assert persisted["cards"]["card-99"]["details"] == "Created by AI."


def test_ai_board_normalizes_alias_operation_and_title_identifiers(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key")

    def fake_request_completion(_message: str, _api_key: str, timeout_seconds: float = 20.0):
        assert timeout_seconds == 20.0
        return {
            "reply": (
                '{"assistant_message":"Moved to Done.","board_update":{"operations":['
                '{"op":"moveToDone","card_id":"Align roadmap themes"}'
                ']}}'
            ),
            "id": "resp-2b",
            "providerModel": "openai/gpt-oss-120b",
            "usage": {"total_tokens": 22},
        }

    monkeypatch.setattr(main_module, "request_completion", fake_request_completion)

    response = client.post(
        "/api/ai/board/user",
        json={"message": "Move Align roadmap themes to done.", "history": []},
    )

    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["assistantMessage"] == "Moved to Done."
    assert payload["boardUpdate"]["operations"][0]["op"] == "move_card"

    done_column = next(column for column in payload["board"]["columns"] if column["id"] == "col-done")
    assert "card-1" in done_column["cardIds"]


def test_ai_board_infers_missing_to_column_from_user_message(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key")

    def fake_request_completion(_message: str, _api_key: str, timeout_seconds: float = 20.0):
        assert timeout_seconds == 20.0
        return {
            "reply": (
                '{"assistantMessage":"Moved card.","boardUpdate":{"operations":['
                '{"op":"move_card","cardId":"Align roadmap themes"}'
                ']}}'
            ),
            "id": "resp-2c",
            "providerModel": "openai/gpt-oss-120b",
            "usage": {"total_tokens": 19},
        }

    monkeypatch.setattr(main_module, "request_completion", fake_request_completion)

    response = client.post(
        "/api/ai/board/user",
        json={"message": "Can you move Align roadmap themes to Done?", "history": []},
    )

    assert response.status_code == 200, response.text
    payload = response.json()
    done_column = next(column for column in payload["board"]["columns"] if column["id"] == "col-done")
    assert "card-1" in done_column["cardIds"]


def test_ai_board_infers_missing_create_fields_from_user_message(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key")

    def fake_request_completion(_message: str, _api_key: str, timeout_seconds: float = 20.0):
        assert timeout_seconds == 20.0
        return {
            "reply": (
                '{"assistantMessage":"Created card.","boardUpdate":{"operations":['
                '{"op":"create_card","cardId":"prepare launch brief"}'
                ']}}'
            ),
            "id": "resp-2d",
            "providerModel": "openai/gpt-oss-120b",
            "usage": {"total_tokens": 21},
        }

    monkeypatch.setattr(main_module, "request_completion", fake_request_completion)

    response = client.post(
        "/api/ai/board/user",
        json={"message": "Create a card in Backlog called Prepare launch brief.", "history": []},
    )

    assert response.status_code == 200, response.text
    payload = response.json()
    created_card_id = next(
        card_id
        for card_id, card in payload["board"]["cards"].items()
        if card["title"] == "Prepare launch brief"
    )
    backlog_column = next(
        column for column in payload["board"]["columns"] if column["id"] == "col-backlog"
    )
    assert created_card_id in backlog_column["cardIds"]


def test_ai_board_invalid_structured_output_is_rejected_safely(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key")

    def fake_request_completion(_message: str, _api_key: str, timeout_seconds: float = 20.0):
        assert timeout_seconds == 20.0
        return {
            "reply": "this is not json",
            "id": "resp-3",
            "providerModel": "openai/gpt-oss-120b",
            "usage": {"total_tokens": 4},
        }

    monkeypatch.setattr(main_module, "request_completion", fake_request_completion)

    board_before = client.get("/api/board/user").json()

    response = client.post(
        "/api/ai/board/user",
        json={"message": "Please reorganize the board.", "history": []},
    )

    assert response.status_code == 502
    assert "valid JSON" in response.json()["detail"]

    board_after = client.get("/api/board/user").json()
    assert board_after == board_before
