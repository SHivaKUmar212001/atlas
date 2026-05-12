from abc import ABC, abstractmethod
from typing import Any, ClassVar, Literal

from pydantic import BaseModel


class SkillManifest(BaseModel):
    name: str
    description: str
    parameters: dict[str, Any]
    risk: Literal["safe", "write", "destructive", "network", "payment"]
    requires_confirmation: bool = False


class Skill(ABC):
    manifest: ClassVar[SkillManifest]

    @abstractmethod
    async def run(self, **kwargs) -> dict[str, Any]:
        """Execute. Must return JSON-serializable dict."""

    async def dry_run(self, **kwargs) -> str:
        return f"Would run {self.manifest.name} with {kwargs}"
