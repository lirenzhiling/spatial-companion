"""Realtime speech-to-text adapter for Alibaba Cloud Model Studio."""

from __future__ import annotations

import asyncio
import logging
from typing import Any

import dashscope
from dashscope.audio.asr import (
    Recognition,
    RecognitionCallback,
    RecognitionResult,
)

from app.core.config import Settings

TranscriptionEvent = dict[str, Any]
logger = logging.getLogger(__name__)


class RealtimeTranscriptionCallback(RecognitionCallback):
    """Bridges DashScope's callback thread into an asyncio queue."""

    def __init__(
        self,
        loop: asyncio.AbstractEventLoop,
        events: asyncio.Queue[TranscriptionEvent | None],
    ) -> None:
        self._loop = loop
        self._events = events
        self.last_error: str | None = None

    def on_open(self) -> None:
        self._put(
            {
                "type": "status",
                "message": "语音识别已连接，请说话……",
            }
        )

    def on_event(self, result: RecognitionResult) -> None:
        sentence = result.get_sentence()
        if not isinstance(sentence, dict):
            return

        text = str(sentence.get("text", "")).strip()
        if not text:
            return

        event_type = (
            "final"
            if RecognitionResult.is_sentence_end(sentence)
            else "partial"
        )
        self._put({"type": event_type, "text": text})

    def on_complete(self) -> None:
        self._put({"type": "status", "message": "本次识别已结束"})

    def on_error(self, result: RecognitionResult) -> None:
        raw_message = (
            getattr(result, "message", None) or "百炼语音识别失败"
        )
        self.last_error = _describe_dashscope_error(str(raw_message))
        logger.error(
            "DashScope transcription failed: request_id=%s status_code=%s "
            "message=%s",
            getattr(result, "request_id", None),
            getattr(result, "status_code", None),
            raw_message,
        )
        self._put({"type": "error", "message": self.last_error})

    def on_close(self) -> None:
        return

    def _put(self, event: TranscriptionEvent) -> None:
        self._loop.call_soon_threadsafe(self._events.put_nowait, event)


def create_recognition(
    settings: Settings,
    sample_rate: int,
    callback: RecognitionCallback,
) -> Recognition:
    """Create one capability-scoped realtime recognition session."""

    dashscope.api_key = settings.dashscope_api_key
    dashscope.base_websocket_api_url = settings.dashscope_websocket_url

    return Recognition(
        model="paraformer-realtime-v2",
        format="pcm",
        sample_rate=sample_rate,
        language_hints=["zh", "en"],
        semantic_punctuation_enabled=False,
        max_sentence_silence=700,
        punctuation_prediction_enabled=True,
        callback=callback,
    )


def _describe_dashscope_error(message: str) -> str:
    if "Access denied by API-Key restrictions" in message:
        return (
            "百炼 API Key 没有实时语音识别权限。请将 Key 权限设为"
            "“全部”，或在自定义权限中允许 paraformer-realtime-v2 "
            "并检查 IP 白名单。"
        )

    if "Invalid response status" in message:
        return (
            "百炼服务地址与 API Key 地域或业务空间不匹配，请检查 "
            "DASHSCOPE_WEBSOCKET_URL。"
        )

    return message
