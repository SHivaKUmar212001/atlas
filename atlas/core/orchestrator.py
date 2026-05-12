from __future__ import annotations

import json
import logging
from typing import Any

from atlas.core.audit import AuditLog
from atlas.core.config import get_config
from atlas.core.permissions import PermissionGate
from atlas.core.router import SkillRouter
from atlas.llm.claude_client import SYSTEM_PROMPT
from atlas.llm.router import LLMRouter
from atlas.skills.registry import SkillRegistry

logger = logging.getLogger(__name__)
MAX_STEPS = 15


class Orchestrator:
    def __init__(self, audit: AuditLog):
        self._audit = audit
        self._llm = LLMRouter()
        self._registry = SkillRegistry()
        self._registry.discover()
        self._skill_router = SkillRouter(self._registry)
        self._permissions = PermissionGate()
        logger.info("Orchestrator ready — %d skills loaded", len(self._registry.skill_names))

    @property
    def permissions(self) -> PermissionGate:
        return self._permissions

    async def handle(self, text: str) -> str:
        self._audit.log("user.input", {"text": text[:200]})
        tools = self._skill_router.select_tools(text)

        messages: list[dict[str, Any]] = [{"role": "user", "content": text}]

        for step in range(MAX_STEPS):
            resp = await self._llm.chat(messages, tools=tools or None, system=SYSTEM_PROMPT)

            if resp.stop_reason == "end_turn" or (not resp.tool_calls and resp.text):
                self._audit.log("assistant.reply", {"text": resp.text[:200]})
                return resp.text

            if resp.text:
                messages.append({"role": "assistant", "content": resp.text})

            if resp.tool_calls:
                assistant_content: list[dict[str, Any]] = []
                if resp.text:
                    assistant_content.append({"type": "text", "text": resp.text})
                for tc in resp.tool_calls:
                    assistant_content.append({
                        "type": "tool_use",
                        "id": tc.id,
                        "name": tc.name,
                        "input": tc.input,
                    })
                messages.append({"role": "assistant", "content": assistant_content})

                tool_results = []
                for tc in resp.tool_calls:
                    skill = self._registry.get(tc.name)
                    if skill:
                        try:
                            await self._permissions.check(
                                tc.name, skill.manifest.risk, tc.input
                            )
                        except Exception as e:
                            tool_results.append({
                                "type": "tool_result",
                                "tool_use_id": tc.id,
                                "content": f"Permission denied: {e}",
                            })
                            continue

                        result = await self._registry.execute(tc.name, tc.input)
                        self._audit.log(
                            "skill.execute",
                            {"skill": tc.name, "params": tc.input},
                            result_summary=json.dumps(result, default=str)[:300],
                        )
                    else:
                        result = {"error": f"Unknown skill: {tc.name}"}

                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": tc.id,
                        "content": json.dumps(result, default=str),
                    })

                messages.append({"role": "user", "content": tool_results})

        return "I've reached my step limit for this request. Please try breaking it into smaller tasks."
