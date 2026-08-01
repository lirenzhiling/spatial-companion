"""Minimal local probe for the configured realtime transcription service."""

from __future__ import annotations

import asyncio
import json

import websockets
from websockets.exceptions import ConnectionClosed

URL = "ws://127.0.0.1:8765/ws/v1/transcribe"
SILENCE_FRAME = bytes(3200)


async def main() -> None:
    async with websockets.connect(URL) as websocket:
        await websocket.send(
            json.dumps(
                {
                    "type": "start",
                    "version": 1,
                    "format": "pcm",
                    "sampleRate": 16000,
                }
            )
        )

        for _ in range(5):
            await websocket.send(SILENCE_FRAME)
            await asyncio.sleep(0.1)

        try:
            while True:
                message = await asyncio.wait_for(
                    websocket.recv(),
                    timeout=5,
                )
                print(message)
        except TimeoutError:
            print('{"type":"probe-complete","message":"no error in 5s"}')
        except ConnectionClosed:
            return


if __name__ == "__main__":
    asyncio.run(main())
