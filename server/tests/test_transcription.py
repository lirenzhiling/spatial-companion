"""Tests for user-facing transcription diagnostics."""

from __future__ import annotations

import unittest

from app.core.transcription import _describe_dashscope_error


class TranscriptionErrorTests(unittest.TestCase):
    def test_api_key_restriction_is_actionable(self) -> None:
        message = _describe_dashscope_error(
            "Access denied by API-Key restrictions."
        )

        self.assertIn("paraformer-realtime-v2", message)
        self.assertIn("IP 白名单", message)

    def test_unknown_error_is_preserved(self) -> None:
        self.assertEqual(
            _describe_dashscope_error("unexpected failure"),
            "unexpected failure",
        )


if __name__ == "__main__":
    unittest.main()

