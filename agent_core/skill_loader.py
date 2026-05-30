"""Dynamic skill loading from Python modules."""

from __future__ import annotations

import importlib.util
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass
class LoadedSkill:
    name: str
    description: str
    input_schema: dict[str, Any]
    module_path: Path
    module: Any

    def to_tool_spec(self) -> dict[str, Any]:
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": self.input_schema,
            },
        }

    def run(self, arguments: dict[str, Any], context: dict[str, Any]) -> Any:
        return self.module.run(arguments, context)


class SkillLoader:
    """Loads skills from a directory."""

    def __init__(self, skills_dir: Path) -> None:
        self.skills_dir = skills_dir

    def load_all(self) -> dict[str, LoadedSkill]:
        skills: dict[str, LoadedSkill] = {}
        if not self.skills_dir.exists():
            return skills

        for path in sorted(self.skills_dir.glob("*.py")):
            if path.name.startswith("_"):
                continue
            skill = self._load_one(path)
            if skill.name in skills:
                raise ValueError(f"Duplicate skill name: {skill.name}")
            skills[skill.name] = skill
        return skills

    def _load_one(self, path: Path) -> LoadedSkill:
        module_name = f"skill_{path.stem}"
        spec = importlib.util.spec_from_file_location(module_name, path)
        if spec is None or spec.loader is None:
            raise ValueError(f"Unable to load skill module: {path}")

        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)

        name = getattr(module, "SKILL_NAME", path.stem)
        description = getattr(
            module,
            "SKILL_DESCRIPTION",
            f"Custom skill loaded from {path.name}",
        )
        input_schema = getattr(module, "INPUT_SCHEMA", None)

        if not callable(getattr(module, "run", None)):
            raise ValueError(f"Skill {path.name} must define a callable run(args, context).")

        if not isinstance(input_schema, dict):
            input_schema = {
                "type": "object",
                "properties": {},
                "additionalProperties": True,
            }

        return LoadedSkill(
            name=str(name),
            description=str(description),
            input_schema=input_schema,
            module_path=path,
            module=module,
        )
