"""Helpers for the lab's skill: where its files are, its name, and finding it in your workspace.

The skill itself lives in ../skills/weekly-ticket-report/ and is shared with TypeScript.
"""

import re
from pathlib import Path

import anthropic
from anthropic.types import Skill

LAB_DIR = Path(__file__).resolve().parent.parent
SKILL_DIR = LAB_DIR / "skills" / "weekly-ticket-report"


def skill_name() -> str:
    """The `name` from SKILL.md's frontmatter. It is also the skill's display name."""
    frontmatter = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8").split("---")[1]
    match = re.search(r"^name:\s*(.+?)\s*$", frontmatter, re.MULTILINE)
    if not match:
        raise ValueError(f"No name: in the frontmatter of {SKILL_DIR / 'SKILL.md'}")
    return match.group(1)


def skill_files() -> list[tuple[str, bytes]]:
    """Every file of the skill, as (path, content). Paths start with the skill's folder name,
    for example "weekly-ticket-report/SKILL.md", because the API needs one top-level folder."""
    return [
        (path.relative_to(SKILL_DIR.parent).as_posix(), path.read_bytes())
        for path in sorted(SKILL_DIR.rglob("*"))
        if path.is_file() and "__pycache__" not in path.parts
    ]


def find_skill(client: anthropic.Anthropic) -> Skill | None:
    """The uploaded skill with this name in your workspace, or None if step 1 hasn't run."""
    name = skill_name()
    return next((s for s in client.skills.list(source="custom") if s.display_name == name), None)
