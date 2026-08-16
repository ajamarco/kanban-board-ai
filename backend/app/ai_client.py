from __future__ import annotations

from typing import Any

import httpx

MODEL_NAME = "openai/gpt-oss-120b"
OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"


class OpenRouterError(RuntimeError):
    """Raised when the OpenRouter request or response is invalid."""


def request_completion(message: str, api_key: str, timeout_seconds: float = 20.0) -> dict[str, Any]:
    payload = {
        "model": MODEL_NAME,
        "messages": [{"role": "user", "content": message}],
    }

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }

    try:
        response = httpx.post(
            OPENROUTER_URL,
            headers=headers,
            json=payload,
            timeout=timeout_seconds,
        )
    except httpx.HTTPError as exc:
        raise OpenRouterError(f"OpenRouter request failed: {exc}") from exc

    if response.status_code >= 400:
        raise OpenRouterError(
            f"OpenRouter returned status {response.status_code}: {response.text}"
        )

    try:
        data = response.json()
    except ValueError as exc:
        raise OpenRouterError("OpenRouter response was not valid JSON.") from exc

    choices = data.get("choices")
    if not isinstance(choices, list) or not choices:
        raise OpenRouterError("OpenRouter response missing choices.")

    first_choice = choices[0]
    if not isinstance(first_choice, dict):
        raise OpenRouterError("OpenRouter response choice payload is invalid.")

    assistant_message = first_choice.get("message")
    if not isinstance(assistant_message, dict):
        raise OpenRouterError("OpenRouter response missing assistant message.")

    content = assistant_message.get("content")
    if not isinstance(content, str) or not content.strip():
        raise OpenRouterError("OpenRouter response content was empty.")

    return {
        "reply": content.strip(),
        "id": data.get("id"),
        "providerModel": data.get("model"),
        "usage": data.get("usage"),
    }