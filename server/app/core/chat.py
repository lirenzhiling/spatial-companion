"""Stateless DeepSeek streaming chat adapter."""

from __future__ import annotations

import json
from collections.abc import Iterator
from typing import Any

import httpx

from app.core.config import Settings


class ChatServiceError(RuntimeError):
    """A safe, user-facing failure from the chat provider."""


def stream_reply(settings: Settings, user_message: str) -> Iterator[bytes]:
    """Forward one DeepSeek completion to the renderer as SSE events."""
    if not settings.deepseek_api_key:
        yield _sse_event(
            "error",
            {"message": "AI service is not configured: set DEEPSEEK_API_KEY."},
        )
        return

    try:
        with httpx.Client(timeout=httpx.Timeout(60.0, connect=10.0)) as client:
            with client.stream(
                "POST",
                f"{settings.deepseek_base_url}/chat/completions",
                headers={
                    "Authorization": f"Bearer {settings.deepseek_api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": settings.deepseek_model,
                    "messages": [
                        {
                            "role": "system",
                            "content": (
                                "Reply naturally in Chinese. Strictly use no more "
                                "than 70 visible Chinese characters, including "
                                "Chinese punctuation, to stay below the 80-character "
                                "display limit. Finish naturally; do not mention "
                                "this limit. Use plain text."
                            ),
                        },
                        {"role": "user", "content": user_message},
                    ],
                    "stream": True,
                },
            ) as response:
                response.raise_for_status()
                for line in response.iter_lines():
                    if not line.startswith("data:"):
                        continue

                    payload_text = line.removeprefix("data:").strip()
                    if payload_text == "[DONE]":
                        yield _sse_event("done", {})
                        return

                    delta = _extract_delta(payload_text)
                    if delta:
                        yield _sse_event("delta", {"text": delta})
    except httpx.TimeoutException:
        yield _sse_event("error", {"message": "AI reply timed out. Please try again."})
    except httpx.HTTPStatusError as error:
        if error.response.status_code in {401, 403}:
            message = "The DeepSeek API key is invalid or unauthorized."
        else:
            message = "The AI service is temporarily unavailable."
        yield _sse_event("error", {"message": message})
    except httpx.HTTPError:
        yield _sse_event(
            "error", {"message": "Could not reach the AI service. Check the network."}
        )


def _extract_delta(payload_text: str) -> str:
    try:
        payload: dict[str, Any] = json.loads(payload_text)
        content = payload["choices"][0]["delta"].get("content", "")
    except (KeyError, IndexError, TypeError, ValueError):
        return ""

    return content if isinstance(content, str) else ""


def _sse_event(event: str, payload: dict[str, str]) -> bytes:
    data = json.dumps(payload, ensure_ascii=False)
    return f"event: {event}\ndata: {data}\n\n".encode("utf-8")
