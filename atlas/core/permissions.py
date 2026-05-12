from __future__ import annotations

import logging
from typing import Any

from atlas.core.config import get_config

logger = logging.getLogger(__name__)

RISK_LEVELS = ("safe", "write", "destructive", "network", "payment")


class PermissionDenied(Exception):
    pass


class PermissionGate:
    def __init__(self):
        self._cfg = get_config().permissions
        self._granted: set[str] = set()
        self._confirm_callback = None

    def set_confirm_callback(self, cb):
        self._confirm_callback = cb

    async def check(self, skill_name: str, risk: str, params: dict[str, Any]) -> bool:
        if risk == "safe" and self._cfg.auto_allow_safe:
            logger.debug("auto-allow safe: %s", skill_name)
            return True

        if risk == "write" and self._cfg.auto_allow_writes:
            logger.debug("auto-allow write: %s", skill_name)
            return True

        grant_key = f"{skill_name}:{risk}"
        if grant_key in self._granted:
            logger.debug("previously granted: %s", grant_key)
            return True

        if self._confirm_callback:
            description = f"Skill '{skill_name}' (risk: {risk}) wants to run with: {params}"
            allowed = await self._confirm_callback(description)
            if allowed:
                if self._cfg.remember_domain_grants:
                    self._granted.add(grant_key)
                return True
            raise PermissionDenied(f"User denied: {skill_name}")

        raise PermissionDenied(f"No confirm callback and action requires approval: {skill_name}")
