"""Tests for the stateless DeepSeek SSE chat adapter."""

from __future__ import annotations

import json
import unittest
from unittest.mock import Mock, patch

from fastapi.testclient import TestClient

from app.core.chat import stream_reply
from app.core.config import Settings
from app.main import app


def settings(api_key: str = "test-key") -> Settings:
    return Settings(
        dashscope_api_key="",
        dashscope_workspace_id="",
        dashscope_websocket_url="",
        deepseek_api_key=api_key,
        deepseek_base_url="https://api.deepseek.com",
        deepseek_model="deepseek-chat",
    )


class ChatTests(unittest.TestCase):
    def test_missing_api_key_emits_sse_error(self) -> None:
        events = b"".join(stream_reply(settings(api_key=""), "hello"))

        self.assertIn(b"event: error", events)
        self.assertIn(b"DEEPSEEK_API_KEY", events)

    @patch("app.core.chat.httpx.Client")
    def test_forwards_deepseek_deltas_as_sse(self, client_class: Mock) -> None:
        client = client_class.return_value.__enter__.return_value
        response = client.stream.return_value.__enter__.return_value
        response.iter_lines.return_value = [
            'data: {"choices": [{"delta": {"content": "Hello"}}]}',
            'data: {"choices": [{"delta": {"content": " world"}}]}',
            "data: [DONE]",
        ]

        events = b"".join(stream_reply(settings(), "hello"))

        self.assertIn(b'event: delta\ndata: {"text": "Hello"}', events)
        self.assertIn(b'event: delta\ndata: {"text": " world"}', events)
        self.assertIn(b"event: done", events)
        request = client.stream.call_args.kwargs["json"]
        self.assertTrue(request["stream"])
        self.assertEqual(request["messages"][-1], {"role": "user", "content": "hello"})
        self.assertEqual(len(request["messages"]), 2)
        self.assertIn(
            "no more than 70 visible Chinese characters",
            request["messages"][0]["content"],
        )

    @patch("app.main.stream_reply")
    def test_reply_endpoint_returns_sse(self, stream: Mock) -> None:
        stream.return_value = iter(
            [
                b"event: delta\ndata: "
                + json.dumps({"text": "Hello"}).encode()
                + b"\n\n",
                b"event: done\ndata: {}\n\n",
            ]
        )
        client = TestClient(app)

        response = client.post(
            "/api/v1/reply/stream",
            json={"text": "hello"},
            headers={"Origin": "null"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.headers["content-type"].startswith("text/event-stream"))
        self.assertIn("event: delta", response.text)
        self.assertEqual(response.headers["access-control-allow-origin"], "null")
        stream.assert_called_once()


if __name__ == "__main__":
    unittest.main()
