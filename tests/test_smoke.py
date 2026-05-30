from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
import sys

from agent_core import TerminalAgent, load_config
from agent_core.history import SessionStore
from agent_core.tools import ToolContext, execute_builtin_tool


class ToolTests(unittest.TestCase):
    def test_file_tools(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            context = ToolContext(workspace_root=root, allowed_roots=[root])

            execute_builtin_tool(
                "write_file",
                {"path": "note.txt", "content": "hello"},
                context,
            )
            content = execute_builtin_tool("read_file", {"path": "note.txt"}, context)
            self.assertEqual(content, "hello")

            listing = execute_builtin_tool("list_directory", {"path": "."}, context)
            self.assertIn("note.txt", listing)

    def test_path_guard(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            context = ToolContext(workspace_root=root, allowed_roots=[root])
            with self.assertRaises(ValueError):
                execute_builtin_tool(
                    "read_file",
                    {"path": str(root.parent / "forbidden.txt")},
                    context,
                )

    def test_run_command(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            context = ToolContext(
                workspace_root=root,
                allowed_roots=[root],
                command_execution_enabled=True,
                command_working_directory=root,
                command_timeout_seconds=5,
                command_max_output_chars=2000,
                command_allowlist=[],
            )
            result = execute_builtin_tool(
                "run_command",
                {"command": f'"{sys.executable}" -c "print(123)"'},
                context,
            )
            self.assertIn('"returncode": 0', result)
            self.assertIn("123", result)


class SessionStoreTests(unittest.TestCase):
    def test_session_store_save_and_load(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            store = SessionStore(base_dir=Path(tmp), session_id="demo", enabled=True)
            store.save([{"role": "user", "content": "hello"}])
            loaded = store.load()
            self.assertEqual(loaded, [{"role": "user", "content": "hello"}])


class AgentSetupTests(unittest.TestCase):
    def test_config_and_skill_loading(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "skills").mkdir()
            (root / "skills" / "demo.py").write_text(
                "\n".join(
                    [
                        "SKILL_NAME = 'demo_skill'",
                        "SKILL_DESCRIPTION = 'demo'",
                        "INPUT_SCHEMA = {'type': 'object', 'properties': {}, 'additionalProperties': False}",
                        "def run(args, context):",
                        "    return {'ok': True}",
                    ]
                ),
                encoding="utf-8",
            )
            (root / "config.json").write_text(
                '\n'.join(
                    [
                        '{',
                        '  "model": "demo-model",',
                        '  "api_key": "",',
                        '  "base_url": "https://example.com/v1",',
                        '  "skills_dir": "skills",',
                        '  "allow_paths": ["."]',
                        '}',
                    ]
                ),
                encoding="utf-8",
            )
            config = load_config(root / "config.json")
            agent = TerminalAgent(config=config, workspace_root=root, config_dir=root)
            self.assertIn("demo_skill", agent.skills)

    def test_agent_history_persistence(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "config.json").write_text(
                '\n'.join(
                    [
                        '{',
                        '  "model": "demo-model",',
                        '  "base_url": "https://example.com/v1",',
                        '  "persist_history": true,',
                        '  "history_dir": ".agent_sessions",',
                        '  "session_id": "test-session",',
                        '  "allow_paths": ["."]',
                        '}',
                    ]
                ),
                encoding="utf-8",
            )

            class FakeClient:
                def create_chat_completion(self, messages, tools):
                    del messages, tools
                    return {"choices": [{"message": {"role": "assistant", "content": "ok"}}]}

            config = load_config(root / "config.json")
            agent = TerminalAgent(config=config, workspace_root=root, config_dir=root)
            agent.client = FakeClient()
            answer = agent.ask("hello")
            self.assertEqual(answer, "ok")
            self.assertGreater(len(agent.history_messages), 0)

            second_agent = TerminalAgent(config=config, workspace_root=root, config_dir=root)
            self.assertEqual(len(second_agent.history_messages), 2)


if __name__ == "__main__":
    unittest.main()
