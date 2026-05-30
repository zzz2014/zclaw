"""Configuration loading for the terminal agent."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

DEFAULT_SYSTEM_PROMPT = (
    "You are a helpful terminal agent. Use tools when needed, keep file "
    "operations safe, and explain your work clearly."
)


@dataclass
class AgentConfig:
    """Runtime configuration for the agent."""

    model: str
    api_key: str = ""
    base_url: str = "https://api.openai.com/v1"
    timeout_seconds: int = 120
    max_steps: int = 8
    system_prompt: str = DEFAULT_SYSTEM_PROMPT
    skills_dir: str = "skills"
    allow_paths: list[str] = field(default_factory=lambda: ["."])
    default_headers: dict[str, str] = field(default_factory=dict)
    persist_history: bool = True
    history_dir: str = ".agent_sessions"
    session_id: str = "default"
    command_execution_enabled: bool = True
    command_timeout_seconds: int = 30
    command_max_output_chars: int = 4000
    command_working_directory: str = "."
    command_allowlist: list[str] = field(default_factory=list)

    def resolved_skills_dir(self, config_dir: Path) -> Path:
        return (config_dir / self.skills_dir).resolve()

    def resolved_allow_paths(self, config_dir: Path) -> list[Path]:
        return [(config_dir / item).resolve() for item in self.allow_paths]

    def resolved_history_dir(self, config_dir: Path) -> Path:
        return (config_dir / self.history_dir).resolve()

    def resolved_command_working_directory(self, config_dir: Path) -> Path:
        return (config_dir / self.command_working_directory).resolve()


def _read_json(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data, dict):
        raise ValueError("Config root must be a JSON object.")
    return data


def load_config(config_path: str | os.PathLike[str]) -> AgentConfig:
    """Load configuration from JSON file."""

    path = Path(config_path).resolve()
    data = _read_json(path)

    api_key = str(data.get("api_key", "") or os.getenv("OPENAI_API_KEY", ""))
    model = str(data.get("model", "")).strip()
    if not model:
        raise ValueError("`model` is required in config.")

    config = AgentConfig(
        model=model,
        api_key=api_key,
        base_url=str(data.get("base_url", "https://api.openai.com/v1")).rstrip("/"),
        timeout_seconds=int(data.get("timeout_seconds", 120)),
        max_steps=int(data.get("max_steps", 8)),
        system_prompt=str(data.get("system_prompt", DEFAULT_SYSTEM_PROMPT)),
        skills_dir=str(data.get("skills_dir", "skills")),
        allow_paths=list(data.get("allow_paths", ["."])),
        default_headers=dict(data.get("default_headers", {})),
        persist_history=bool(data.get("persist_history", True)),
        history_dir=str(data.get("history_dir", ".agent_sessions")),
        session_id=str(data.get("session_id", "default")),
        command_execution_enabled=bool(data.get("command_execution_enabled", True)),
        command_timeout_seconds=int(data.get("command_timeout_seconds", 30)),
        command_max_output_chars=int(data.get("command_max_output_chars", 4000)),
        command_working_directory=str(data.get("command_working_directory", ".")),
        command_allowlist=[str(item) for item in data.get("command_allowlist", [])],
    )

    if config.max_steps < 1:
        raise ValueError("`max_steps` must be at least 1.")
    if config.timeout_seconds < 1:
        raise ValueError("`timeout_seconds` must be at least 1.")
    if config.command_timeout_seconds < 1:
        raise ValueError("`command_timeout_seconds` must be at least 1.")
    if config.command_max_output_chars < 100:
        raise ValueError("`command_max_output_chars` must be at least 100.")

    return config
