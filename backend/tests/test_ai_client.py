from __future__ import annotations

from typing import Any

import app.ai_client as ai_client


class _FakeResponse:
    def __init__(self, status_code: int, payload: dict[str, Any], text: str = "") -> None:
        self.status_code = status_code
        self._payload = payload
        self.text = text

    def json(self) -> dict[str, Any]:
        return self._payload


def test_request_completion_formats_openrouter_request(monkeypatch) -> None:
    captured: dict[str, Any] = {}

    def fake_post(url: str, *, headers: dict[str, str], json: dict[str, Any], timeout: float):
        captured["url"] = url
        captured["headers"] = headers
        captured["json"] = json
        captured["timeout"] = timeout
        return _FakeResponse(
            status_code=200,
            payload={
                "id": "gen-123",
                "model": "openai/gpt-oss-120b",
                "choices": [{"message": {"content": "4"}}],
                "usage": {"total_tokens": 12},
            },
        )

    monkeypatch.setattr(ai_client.httpx, "post", fake_post)

    result = ai_client.request_completion("2+2", api_key="test-key")

    assert captured["url"] == ai_client.OPENROUTER_URL
    assert captured["headers"]["Authorization"] == "Bearer test-key"
    assert captured["json"]["model"] == ai_client.MODEL_NAME
    assert captured["json"]["messages"] == [{"role": "user", "content": "2+2"}]
    assert result["reply"] == "4"
    assert result["id"] == "gen-123"
