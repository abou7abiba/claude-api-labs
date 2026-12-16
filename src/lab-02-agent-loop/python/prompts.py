"""Loads prompt text from the lab's shared `prompts/` folder (also used by the TypeScript code).

There is one Markdown file per exercise (for example `prompts/Exc_02.md`), and each prompt sits
under its own `## Section` heading. An exercise can also set its model and effort in optional
`## Model` and `## Effort` sections (see `load_model` and `load_effort`).
"""

import os
import re
from pathlib import Path
from typing import Literal, cast, get_args

Effort = Literal["low", "medium", "high", "xhigh", "max"]
EFFORT_LEVELS: tuple[str, ...] = get_args(Effort)
DEFAULT_EFFORT: Effort = "medium"
DEFAULT_MODEL = "claude-opus-5-5"

PROMPTS_DIR = Path(__file__).resolve().parent.parent / "prompts"
_SECTION_HEADING = re.compile(r"^##\s+(.+?)\s*$")


def load_prompts(exercise: str) -> dict[str, str]:
    """Return every section of prompts/<exercise>.md as {section name: text}."""
    text = (PROMPTS_DIR / f"{exercise}.md").read_text(encoding="utf-8")
    text = re.sub(r"<!--.*?-->", "", text, flags=re.DOTALL)

    sections: dict[str, str] = {}
    name: str | None = None
    body: list[str] = []
    for line in text.splitlines():
        heading = _SECTION_HEADING.match(line)
        if heading:
            if name is not None:
                sections[name] = "\n".join(body).strip()
            name, body = heading.group(1), []
        elif name is not None:
            body.append(line)
    if name is not None:
        sections[name] = "\n".join(body).strip()
    return sections


def load_prompt(exercise: str, section: str) -> str:
    """Return the text under `## <section>` in prompts/<exercise>.md (case-insensitive)."""
    sections = load_prompts(exercise)
    for name, body in sections.items():
        if name.lower() == section.lower():
            return body
    raise KeyError(
        f'No "## {section}" section in prompts/{exercise}.md. Found: {", ".join(sections) or "none"}'
    )


def _optional_section(exercise: str, section: str) -> str:
    """Return the text under `## <section>`, or "" if the exercise has no such section."""
    return next((body for name, body in load_prompts(exercise).items() if name.lower() == section.lower()), "")


def load_model(exercise: str) -> str:
    """Return the model id for an exercise, for `model=...`.

    Order: the exercise's `## Model` section in prompts/<exercise>.md, then CLAUDE_MODEL
    (from .env or the shell), then "claude-opus-5-5". The id is used as written.
    """
    value = (_optional_section(exercise, "Model") or os.environ.get("CLAUDE_MODEL") or DEFAULT_MODEL).strip()
    if not value or any(c.isspace() for c in value):
        raise ValueError(f'Model "{value}" is not valid: put only the model id, such as claude-opus-5-5')
    return value


def load_effort(exercise: str) -> Effort:
    """Return the effort for an exercise, for `output_config={"effort": ...}`.

    Order: the exercise's `## Effort` section in prompts/<exercise>.md, then CLAUDE_EFFORT
    (from .env or the shell), then "medium".
    """
    value = (_optional_section(exercise, "Effort") or os.environ.get("CLAUDE_EFFORT") or DEFAULT_EFFORT).strip().lower()
    if value not in EFFORT_LEVELS:
        raise ValueError(f'Effort "{value}" is not valid. Use one of: {", ".join(EFFORT_LEVELS)}')
    return cast(Effort, value)
