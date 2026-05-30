"""Built-in tools for file operations."""

from __future__ import annotations

import json
import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Any


def _is_relative_to(path: Path, parent: Path) -> bool:
    try:
        path.relative_to(parent)
        return True
    except ValueError:
        return False


@dataclass
class ToolContext:
    workspace_root: Path
    allowed_roots: list[Path]

    def resolve_path(self, raw_path: str) -> Path:
        candidate = Path(raw_path)
        if not candidate.is_absolute():
            candidate = self.workspace_root / candidate
        resolved = candidate.resolve()
        if not any(_is_relative_to(resolved, root) for root in self.allowed_roots):
            allowed = ", ".join(str(item) for item in self.allowed_roots)
            raise ValueError(f"Path is outside allowed roots: {resolved}. Allowed: {allowed}")
        return resolved


def _json_result(payload: Any) -> str:
    return json.dumps(payload, ensure_ascii=False, indent=2)


BUILTIN_TOOLS: list[dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "list_directory",
            "description": "List files and directories under a path.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "Directory path to inspect."}
                },
                "required": ["path"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": "Read the text content of a file.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string"},
                    "encoding": {"type": "string", "default": "utf-8"},
                },
                "required": ["path"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "write_file",
            "description": "Write text to a file, optionally overwriting it.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string"},
                    "content": {"type": "string"},
                    "encoding": {"type": "string", "default": "utf-8"},
                    "overwrite": {"type": "boolean", "default": True},
                },
                "required": ["path", "content"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "append_file",
            "description": "Append text content to a file.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string"},
                    "content": {"type": "string"},
                    "encoding": {"type": "string", "default": "utf-8"},
                },
                "required": ["path", "content"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "make_directory",
            "description": "Create a directory recursively.",
            "parameters": {
                "type": "object",
                "properties": {"path": {"type": "string"}},
                "required": ["path"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "delete_path",
            "description": "Delete a file or directory.",
            "parameters": {
                "type": "object",
                "properties": {"path": {"type": "string"}},
                "required": ["path"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "stat_path",
            "description": "Get metadata for a file or directory.",
            "parameters": {
                "type": "object",
                "properties": {"path": {"type": "string"}},
                "required": ["path"],
                "additionalProperties": False,
            },
        },
    },
]


def execute_builtin_tool(name: str, arguments: dict[str, Any], context: ToolContext) -> str:
    if name == "list_directory":
        path = context.resolve_path(arguments["path"])
        if not path.exists():
            raise FileNotFoundError(path)
        if not path.is_dir():
            raise NotADirectoryError(path)
        items = []
        for item in sorted(path.iterdir(), key=lambda entry: entry.name.lower()):
            items.append(
                {
                    "name": item.name,
                    "path": str(item),
                    "type": "directory" if item.is_dir() else "file",
                }
            )
        return _json_result(items)

    if name == "read_file":
        path = context.resolve_path(arguments["path"])
        encoding = arguments.get("encoding", "utf-8")
        return path.read_text(encoding=encoding)

    if name == "write_file":
        path = context.resolve_path(arguments["path"])
        encoding = arguments.get("encoding", "utf-8")
        overwrite = bool(arguments.get("overwrite", True))
        if path.exists() and not overwrite:
            raise FileExistsError(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        content = arguments["content"]
        path.write_text(content, encoding=encoding)
        return _json_result({"status": "ok", "path": str(path), "bytes": len(content.encode(encoding))})

    if name == "append_file":
        path = context.resolve_path(arguments["path"])
        encoding = arguments.get("encoding", "utf-8")
        path.parent.mkdir(parents=True, exist_ok=True)
        content = arguments["content"]
        with path.open("a", encoding=encoding) as handle:
            handle.write(content)
        return _json_result({"status": "ok", "path": str(path), "bytes": len(content.encode(encoding))})

    if name == "make_directory":
        path = context.resolve_path(arguments["path"])
        path.mkdir(parents=True, exist_ok=True)
        return _json_result({"status": "ok", "path": str(path)})

    if name == "delete_path":
        path = context.resolve_path(arguments["path"])
        if path.is_dir():
            shutil.rmtree(path)
        elif path.exists():
            path.unlink()
        else:
            raise FileNotFoundError(path)
        return _json_result({"status": "ok", "path": str(path)})

    if name == "stat_path":
        path = context.resolve_path(arguments["path"])
        stat = path.stat()
        return _json_result(
            {
                "path": str(path),
                "exists": True,
                "is_file": path.is_file(),
                "is_dir": path.is_dir(),
                "size": stat.st_size,
            }
        )

    raise ValueError(f"Unknown built-in tool: {name}")
