from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass, field
from typing import Any

import httpx

from atlas.core.config import get_config

logger = logging.getLogger(__name__)

OLLAMA_BASE = "http://localhost:11434"


@dataclass
class OllamaResponse:
    text: str = ""
    tool_calls: list = field(default_factory=list)
    stop_reason: str = "end_turn"


class OllamaClient:
    def __init__(self):
        self._model = get_config().llm.ollama_model
        self._client = httpx.AsyncClient(base_url=OLLAMA_BASE, timeout=120.0)

    async def chat(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]] | None = None,
        system: str = "",
    ) -> OllamaResponse:
        ollama_messages = []
        if system:
            ollama_messages.append({"role": "system", "content": system})

        for msg in messages:
            if msg["role"] == "tool":
                ollama_messages.append({
                    "role": "assistant",
                    "content": f"[Tool result]: {msg.get('content', '')}",
                })
            else:
                content = msg.get("content", "")
                if isinstance(content, list):
                    content = " ".join(
                        b.get("text", "") for b in content if isinstance(b, dict)
                    )
                ollama_messages.append({"role": msg["role"], "content": content})

        payload = {"model": self._model, "messages": ollama_messages, "stream": False}
        try:
            resp = await self._client.post("/api/chat", json=payload)
            resp.raise_for_status()
            data = resp.json()
            return OllamaResponse(text=data.get("message", {}).get("content", ""))
        except (httpx.HTTPError, Exception) as e:
            logger.error("Ollama request failed: %s", e)
            return OllamaResponse(text=f"[Offline mode error: {e}]")

    async def is_available(self) -> bool:
        try:
            resp = await self._client.get("/api/tags")
            return resp.status_code == 200
        except httpx.HTTPError:
            return False

    async def close(self):
        await self._client.aclose()
