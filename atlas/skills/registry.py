from __future__ import annotations

import importlib
import inspect
import logging
import pkgutil
from typing import Any

from atlas.skills.base import Skill

logger = logging.getLogger(__name__)


class SkillRegistry:
    def __init__(self):
        self._skills: dict[str, Skill] = {}

    def register(self, skill: Skill):
        name = skill.manifest.name
        self._skills[name] = skill
        logger.info("Registered skill: %s", name)

    def discover(self):
        import atlas.skills as skills_pkg

        for importer, modname, ispkg in pkgutil.walk_packages(
            skills_pkg.__path__, prefix="atlas.skills."
        ):
            try:
                mod = importlib.import_module(modname)
            except Exception as e:
                logger.warning("Failed to import skill module %s: %s", modname, e)
                continue

            for _name, obj in inspect.getmembers(mod, inspect.isclass):
                if (
                    issubclass(obj, Skill)
                    and obj is not Skill
                    and hasattr(obj, "manifest")
                ):
                    try:
                        instance = obj()
                        self.register(instance)
                    except Exception as e:
                        logger.warning("Failed to instantiate %s: %s", _name, e)

    def get(self, name: str) -> Skill | None:
        return self._skills.get(name)

    def tool_definitions(self) -> list[dict[str, Any]]:
        tools = []
        for skill in self._skills.values():
            m = skill.manifest
            tools.append({
                "name": m.name,
                "description": m.description,
                "input_schema": m.parameters,
            })
        return tools

    async def execute(self, name: str, params: dict[str, Any]) -> dict[str, Any]:
        skill = self._skills.get(name)
        if skill is None:
            return {"error": f"Unknown skill: {name}"}
        try:
            return await skill.run(**params)
        except Exception as e:
            logger.error("Skill %s failed: %s", name, e, exc_info=True)
            return {"error": str(e)}

    @property
    def skill_names(self) -> list[str]:
        return list(self._skills.keys())
