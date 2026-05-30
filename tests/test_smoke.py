from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from agent_core import TerminalAgent, load_config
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


if __name__ == "__main__":
    unittest.main()
