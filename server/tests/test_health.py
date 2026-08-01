"""Server smoke tests that do not require paid API credentials."""

from __future__ import annotations

import os
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.main import app


class HealthTests(unittest.TestCase):
    def setUp(self) -> None:
        self.client = TestClient(app)

    def test_health_reports_unconfigured_transcription(self) -> None:
        with patch.dict(
            os.environ,
            {"DASHSCOPE_API_KEY": "", "DEEPSEEK_API_KEY": ""},
        ):
            response = self.client.get(
                "/health",
                headers={"Origin": "null"},
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {
                "status": "ok",
                "transcriptionConfigured": False,
                "llmConfigured": False,
            },
        )
        self.assertEqual(
            response.headers["access-control-allow-origin"],
            "null",
        )

    def test_websocket_explains_missing_api_key(self) -> None:
        with patch.dict(os.environ, {"DASHSCOPE_API_KEY": ""}):
            with self.client.websocket_connect(
                "/ws/v1/transcribe"
            ) as websocket:
                message = websocket.receive_json()

        self.assertEqual(message["type"], "error")
        self.assertIn("DASHSCOPE_API_KEY", message["message"])


if __name__ == "__main__":
    unittest.main()
