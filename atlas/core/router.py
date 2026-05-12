from __future__ import annotations

import logging
from typing import Any

from atlas.skills.registry import SkillRegistry

logger = logging.getLogger(__name__)


class SkillRouter:
    """Decides which skills to surface to the LLM based on the user query.
    For Phase 0, all registered skills are surfaced. Future: semantic filtering."""

    def __init__(self, registry: SkillRegistry):
        self._registry = registry

    def select_tools(self, user_text: str) -> list[dict[str, Any]]:
        return self._registry.tool_definitions()
