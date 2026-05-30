"""Interactive terminal agent."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .client import OpenAICompatibleClient
from .config import AgentConfig
from .history import SessionStore
from .skill_loader import SkillLoader
from .tools import BUILTIN_TOOLS, ToolContext, execute_builtin_tool


class TerminalAgent:
    """A minimal tool-using terminal agent."""

    def __init__(self, config: AgentConfig, workspace_root: Path, config_dir: Path) -> None:
        self.config = config
        self.workspace_root = workspace_root.resolve()
        self.config_dir = config_dir.resolve()
        self.client = OpenAICompatibleClient(config)
        self.skill_loader = SkillLoader(config.resolved_skills_dir(self.config_dir))
        self.skills = self.skill_loader.load_all()
        allowed_roots = config.resolved_allow_paths(self.config_dir)
        command_working_directory = config.resolved_command_working_directory(self.config_dir)
        if not any(
            command_working_directory == root or command_working_directory.is_relative_to(root)
            for root in allowed_roots
        ):
            allowed = ", ".join(str(item) for item in allowed_roots)
            raise ValueError(
                "command_working_directory must stay inside allow_paths. "
                f"Got {command_working_directory}. Allowed: {allowed}"
            )

        self.tool_context = ToolContext(
            workspace_root=self.workspace_root,
            allowed_roots=allowed_roots,
            command_execution_enabled=config.command_execution_enabled,
            command_working_directory=command_working_directory,
            command_timeout_seconds=config.command_timeout_seconds,
            command_max_output_chars=config.command_max_output_chars,
            command_allowlist=config.command_allowlist,
        )
        self.session_store = SessionStore(
            base_dir=config.resolved_history_dir(self.config_dir),
            session_id=config.session_id,
            enabled=config.persist_history,
        )
        self.history_messages = self.session_store.load()

    def available_tools(self) -> list[dict[str, Any]]:
        tools = BUILTIN_TOOLS
        if not self.config.command_execution_enabled:
            tools = [
                item for item in BUILTIN_TOOLS if item["function"]["name"] != "run_command"
            ]
        return tools + [skill.to_tool_spec() for skill in self.skills.values()]

    def reload_skills(self) -> None:
        self.skills = self.skill_loader.load_all()

    def clear_history(self) -> None:
        self.history_messages = []
        self.session_store.clear()

    def history_info(self) -> dict[str, Any]:
        return {
            "session_id": self.config.session_id,
            "history_path": str(self.session_store.path),
            "message_count": len(self.history_messages),
            "persist_history": self.config.persist_history,
        }

    def ask(self, user_text: str) -> str:
        messages: list[dict[str, Any]] = [
            {"role": "system", "content": self.config.system_prompt},
            *self.history_messages,
            {"role": "user", "content": user_text},
        ]

        for _ in range(self.config.max_steps):
            response = self.client.create_chat_completion(messages, self.available_tools())
            message = self._extract_message(response)
            tool_calls = message.get("tool_calls", [])

            assistant_payload: dict[str, Any] = {"role": "assistant"}
            if "content" in message:
                assistant_payload["content"] = message.get("content")
            if tool_calls:
                assistant_payload["tool_calls"] = tool_calls
            messages.append(assistant_payload)

            if not tool_calls:
                self.history_messages = messages[1:]
                self.session_store.save(self.history_messages)
                return self._extract_text(message.get("content"))

            for tool_call in tool_calls:
                tool_name = tool_call["function"]["name"]
                raw_arguments = tool_call["function"].get("arguments", "{}")
                try:
                    arguments = json.loads(raw_arguments) if raw_arguments else {}
                except json.JSONDecodeError as exc:
                    raise RuntimeError(
                        f"Tool call arguments are not valid JSON for {tool_name}: {raw_arguments}"
                    ) from exc

                result = self._execute_tool(tool_name, arguments)
                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": tool_call["id"],
                        "content": result,
                    }
                )

        raise RuntimeError("Agent reached the maximum number of tool steps.")

    def _execute_tool(self, name: str, arguments: dict[str, Any]) -> str:
        if any(item["function"]["name"] == name for item in BUILTIN_TOOLS):
            return execute_builtin_tool(name, arguments, self.tool_context)
        if name in self.skills:
            result = self.skills[name].run(
                arguments,
                {
                    "workspace_root": str(self.workspace_root),
                    "config_dir": str(self.config_dir),
                },
            )
            if isinstance(result, str):
                return result
            return json.dumps(result, ensure_ascii=False, indent=2)
        raise ValueError(f"Unknown tool or skill: {name}")

    @staticmethod
    def _extract_message(response: dict[str, Any]) -> dict[str, Any]:
        try:
            return response["choices"][0]["message"]
        except (KeyError, IndexError, TypeError) as exc:
            raise RuntimeError(f"Unexpected API response: {response}") from exc

    @staticmethod
    def _extract_text(content: Any) -> str:
        if content is None:
            return ""
        if isinstance(content, str):
            return content
        if isinstance(content, list):
            parts: list[str] = []
            for item in content:
                if isinstance(item, dict) and item.get("type") == "text":
                    parts.append(str(item.get("text", "")))
                elif isinstance(item, str):
                    parts.append(item)
            return "".join(parts)
        return str(content)
