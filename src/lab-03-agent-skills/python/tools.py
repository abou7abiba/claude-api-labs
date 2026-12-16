"""The lab's tool: its definition (shared with TypeScript) and its implementation.

The tool *definition* lives in ../prompts/tools.json. It is what Claude sees.
The tool *implementation* lives here. It is what your code runs when Claude asks for the tool.
The tickets are fake (../data/tickets.json). In a real app this would call your helpdesk's API
(Zendesk, Freshdesk, Jira Service Management, ...).
"""

import json
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, cast

from anthropic.types import ToolParam

LAB_DIR = Path(__file__).resolve().parent.parent
_DATA = json.loads((LAB_DIR / "data" / "tickets.json").read_text(encoding="utf-8"))


def load_tools(*names: str) -> list[ToolParam]:
    """Return the tool definitions from tools.json: all of them, or only the ones named."""
    tools = cast(list[ToolParam], json.loads((LAB_DIR / "prompts" / "tools.json").read_text(encoding="utf-8")))
    return [t for t in tools if not names or t["name"] in names]


def _ts(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def get_recent_tickets(days: int) -> str:
    """Tickets created or updated in the last `days` days, newest update first, as JSON."""
    if not 1 <= days <= 30:
        raise ValueError(f"days must be between 1 and 30, got {days}.")
    since = _ts(_DATA["as_of"]) - timedelta(days=days)
    tickets = [t for t in _DATA["tickets"] if _ts(t["updated_at"]) >= since]
    tickets.sort(key=lambda t: t["updated_at"], reverse=True)
    return json.dumps({"as_of": _DATA["as_of"], "days": days, "count": len(tickets), "tickets": tickets})


TOOL_FUNCTIONS = {"get_recent_tickets": get_recent_tickets}


def run_tool(name: str, tool_input: dict[str, Any]) -> str:
    """Run the tool Claude asked for. Raises ValueError for unknown tools or bad input."""
    if name not in TOOL_FUNCTIONS:
        raise ValueError(f"Unknown tool: {name}")
    return TOOL_FUNCTIONS[name](**tool_input)
