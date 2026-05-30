"""Example skill that summarizes plain text statistics."""

from __future__ import annotations

SKILL_NAME = "text_summary"
SKILL_DESCRIPTION = "Count lines, words, and characters in a text block."
INPUT_SCHEMA = {
    "type": "object",
    "properties": {
        "text": {
            "type": "string",
            "description": "Text to analyze.",
        }
    },
    "required": ["text"],
    "additionalProperties": False,
}


def run(args: dict, context: dict) -> dict:
    text = str(args["text"])
    lines = text.splitlines()
    words = text.split()
    return {
        "skill": SKILL_NAME,
        "workspace_root": context.get("workspace_root"),
        "line_count": len(lines),
        "word_count": len(words),
        "character_count": len(text),
    }
