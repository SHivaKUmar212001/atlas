from __future__ import annotations

import sys
from pathlib import Path
from pydantic import BaseModel
from pydantic_settings import BaseSettings

if sys.version_info >= (3, 11):
    import tomllib
else:
    import tomli as tomllib


def _find_config() -> Path:
    candidates = [
        Path.cwd() / "config.toml",
        Path(__file__).resolve().parents[2] / "config.toml",
    ]
    for p in candidates:
        if p.exists():
            return p
    raise FileNotFoundError("config.toml not found")


class LLMConfig(BaseModel):
    primary: str = "claude"
    claude_model: str = "claude-sonnet-4-7"
    ollama_model: str = "llama3.2:3b"
    offline_after_failures: int = 2


class InterfaceConfig(BaseModel):
    mode: str = "tray_popup"
    hotkey: str = "ctrl+space"
    wake_word: str = "atlas"
    tts_voice: str = "en-IN-NeerjaNeural"


class MemoryConfig(BaseModel):
    chroma_path: str = "data/chroma"
    sqlite_path: str = "data/atlas.db"
    indexed_dirs: list[str] = []
    retention_days: int = 30


class PermissionsConfig(BaseModel):
    auto_allow_safe: bool = True
    auto_allow_writes: bool = False
    auto_allow_destructive: bool = False
    remember_domain_grants: bool = True


class CrewConfig(BaseModel):
    enable: bool = True
    max_parallel_waves: int = 4
    step_budget: int = 25


class AtlasConfig(BaseSettings):
    llm: LLMConfig = LLMConfig()
    interface: InterfaceConfig = InterfaceConfig()
    memory: MemoryConfig = MemoryConfig()
    permissions: PermissionsConfig = PermissionsConfig()
    crew: CrewConfig = CrewConfig()

    @classmethod
    def load(cls) -> AtlasConfig:
        path = _find_config()
        with open(path, "rb") as f:
            raw = tomllib.load(f)
        return cls(**raw)


_config: AtlasConfig | None = None


def get_config() -> AtlasConfig:
    global _config
    if _config is None:
        _config = AtlasConfig.load()
    return _config
