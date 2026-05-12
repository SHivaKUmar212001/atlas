from __future__ import annotations

import logging
from typing import Any

from atlas.core.config import get_config
from atlas.llm.claude_client import ClaudeClient, LLMResponse
from atlas.llm.ollama_client import OllamaClient

logger = logging.getLogger(__name__)


class LLMRouter:
    def __init__(self):
        cfg = get_config().llm
        self._primary = cfg.primary
        self._failure_threshold = cfg.offline_after_failures
        self._consecutive_failures = 0
        self._claude = ClaudeClient()
        self._ollama = OllamaClient()

    @property
    def is_offline(self) -> bool:
        return self._consecutive_failures >= self._failure_threshold

    async def chat(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]] | None = None,
        system: str = "",
    ) -> LLMResponse:
        if not self.is_offline:
            try:
                resp = await self._claude.chat(messages, tools=tools, system=system)
                self._consecutive_failures = 0
                return resp
            except Exception as e:
                self._consecutive_failures += 1
                logger.warning(
                    "Claude API failed (%d/%d): %s",
                    self._consecutive_failures,
                    self._failure_threshold,
                    e,
                )
                if not self.is_offline:
                    raise

        logger.info("Routing to Ollama (offline mode)")
        ollama_resp = await self._ollama.chat(messages, tools=tools, system=system)
        return LLMResponse(
            text=ollama_resp.text,
            tool_calls=[],
            stop_reason="end_turn",
        )

    def reset_online(self):
        self._consecutive_failures = 0
