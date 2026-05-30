"""Session history persistence for the terminal agent."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any


def _safe_session_id(value: str) -> str:
    text = re.sub(r"[^A-Za-z0-9._-]+", "_", value.strip())
    return text or "default"


@dataclass
class SessionStore:
    """Persist and restore conversation history."""

    base_dir: Path
    session_id: str
    enabled: bool = True

    @property
    def path(self) -> Path:
        return self.base_dir / f"{_safe_session_id(self.session_id)}.json"

    def load(self) -> list[dict[str, Any]]:
        if not self.enabled or not self.path.exists():
            return []

        with self.path.open("r", encoding="utf-8") as handle:
            payload = json.load(handle)

        messages = payload.get("messages", [])
        if not isinstance(messages, list):
            raise ValueError(f"Invalid history format in {self.path}")

        cleaned: list[dict[str, Any]] = []
        for item in messages:
            if not isinstance(item, dict):
                continue
            role = item.get("role")
            if role not in {"user", "assistant", "tool"}:
                continue
            cleaned.append(item)
        return cleaned

    def save(self, messages: list[dict[str, Any]]) -> None:
        if not self.enabled:
            return

        self.base_dir.mkdir(parents=True, exist_ok=True)
        payload = {
            "session_id": _safe_session_id(self.session_id),
            "message_count": len(messages),
            "messages": messages,
        }
        with self.path.open("w", encoding="utf-8") as handle:
            json.dump(payload, handle, ensure_ascii=False, indent=2)

    def clear(self) -> None:
        if self.path.exists():
            self.path.unlink()
