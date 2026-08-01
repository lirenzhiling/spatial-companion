"""FastAPI entry point for Spatial Companion."""

from __future__ import annotations

import asyncio
from contextlib import suppress
from typing import Any

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from app.core.chat import stream_reply
from app.core.config import Settings
from app.core.transcription import (
    RealtimeTranscriptionCallback,
    TranscriptionEvent,
    create_recognition,
)

app = FastAPI(title="Spatial Companion", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "null"],
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


class ReplyRequest(BaseModel):
    text: str = Field(min_length=1, max_length=1_000)


@app.get("/health")
async def health() -> dict[str, Any]:
    settings = Settings.from_environment()
    return {
        "status": "ok",
        "transcriptionConfigured": bool(settings.dashscope_api_key),
        "llmConfigured": bool(settings.deepseek_api_key),
    }


@app.post("/api/v1/reply/stream")
def reply_stream(request: ReplyRequest) -> StreamingResponse:
    settings = Settings.from_environment()
    return StreamingResponse(
        stream_reply(settings, request.text.strip()),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


@app.websocket("/ws/v1/transcribe")
async def transcribe(websocket: WebSocket) -> None:
    await websocket.accept()
    settings = Settings.from_environment()

    if not settings.dashscope_api_key:
        await websocket.send_json(
            {
                "type": "error",
                "message": (
                    "语音服务未配置：请在 server/.env 中设置 "
                    "DASHSCOPE_API_KEY"
                ),
            }
        )
        await websocket.close(code=1011, reason="transcription not configured")
        return

    try:
        start_message = await websocket.receive_json()
    except (ValueError, WebSocketDisconnect):
        return

    if (
        start_message.get("type") != "start"
        or start_message.get("version") != 1
        or start_message.get("format") != "pcm"
    ):
        await websocket.send_json(
            {"type": "error", "message": "不支持的语音协议"}
        )
        await websocket.close(code=1003, reason="unsupported protocol")
        return

    sample_rate = int(start_message.get("sampleRate", 16_000))
    if not 8_000 <= sample_rate <= 96_000:
        await websocket.send_json(
            {"type": "error", "message": "不支持的麦克风采样率"}
        )
        await websocket.close(code=1003, reason="unsupported sample rate")
        return

    loop = asyncio.get_running_loop()
    events: asyncio.Queue[TranscriptionEvent | None] = asyncio.Queue()
    callback = RealtimeTranscriptionCallback(loop, events)
    recognition = create_recognition(settings, sample_rate, callback)
    sender = asyncio.create_task(_send_events(websocket, events))
    started = False

    try:
        await asyncio.to_thread(recognition.start)
        started = True

        while True:
            message = await websocket.receive()
            if message["type"] == "websocket.disconnect":
                break

            audio = message.get("bytes")
            if audio:
                await asyncio.to_thread(
                    recognition.send_audio_frame,
                    audio,
                )
    except WebSocketDisconnect:
        pass
    except Exception as error:
        if callback.last_error is None:
            with suppress(RuntimeError):
                await websocket.send_json(
                    {"type": "error", "message": str(error)}
                )
    finally:
        if started:
            with suppress(Exception):
                await asyncio.to_thread(recognition.stop)

        await events.put(None)
        with suppress(Exception):
            await sender


async def _send_events(
    websocket: WebSocket,
    events: asyncio.Queue[TranscriptionEvent | None],
) -> None:
    while True:
        event = await events.get()
        if event is None:
            return

        try:
            await websocket.send_json(event)
        except (RuntimeError, WebSocketDisconnect):
            return
