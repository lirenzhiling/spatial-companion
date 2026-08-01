"""Environment-backed server configuration."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

SERVER_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(SERVER_ROOT / ".env")


@dataclass(frozen=True)
class Settings:
    dashscope_api_key: str
    dashscope_workspace_id: str
    dashscope_websocket_url: str
    deepseek_api_key: str
    deepseek_base_url: str
    deepseek_model: str

    @classmethod
    def from_environment(cls) -> "Settings":
        workspace_id = os.getenv("DASHSCOPE_WORKSPACE_ID", "").strip()
        configured_url = os.getenv("DASHSCOPE_WEBSOCKET_URL", "").strip()

        if configured_url:
            websocket_url = configured_url
        else:
            websocket_url = (
                "wss://dashscope.aliyuncs.com/api-ws/v1/inference"
            )

        return cls(
            dashscope_api_key=os.getenv("DASHSCOPE_API_KEY", "").strip(),
            dashscope_workspace_id=workspace_id,
            dashscope_websocket_url=websocket_url,
            deepseek_api_key=os.getenv("DEEPSEEK_API_KEY", "").strip(),
            deepseek_base_url=os.getenv(
                "DEEPSEEK_BASE_URL", "https://api.deepseek.com"
            ).strip().rstrip("/"),
            deepseek_model=os.getenv(
                "DEEPSEEK_MODEL", "deepseek-chat"
            ).strip(),
        )
