"""The lab's tools and support data, shared with TypeScript through ../prompts and ../data.

Tool *definitions* live in ../prompts/tools.json. They are what Claude sees.
Tool *implementations* live here. They are what your code runs when Claude asks for a tool.
get_recent_tickets is the same tool as in Lab 03. The data is fake: tickets.json (from Lab 03),
threads/*.md (long conversations, from generate_threads.py), help_center.json and sla_policy.md.
"""

import json
import re
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, cast

from anthropic.types import ToolParam

LAB_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = LAB_DIR / "data"
_TICKETS = json.loads((DATA_DIR / "tickets.json").read_text(encoding="utf-8"))
_HELP = json.loads((DATA_DIR / "help_center.json").read_text(encoding="utf-8"))["articles"]


def load_tools(*names: str) -> list[ToolParam]:
    """Return the tool definitions from tools.json: all of them, or only the ones named."""
    tools = cast(list[ToolParam], json.loads((LAB_DIR / "prompts" / "tools.json").read_text(encoding="utf-8")))
    return [t for t in tools if not names or t["name"] in names]


def _json(value: Any) -> str:
    """Compact JSON, byte-identical to JSON.stringify in the TypeScript version."""
    return json.dumps(value, separators=(",", ":"), ensure_ascii=False)


def _ts(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


# ---------------------------------------------------------------------------------- tools
def get_recent_tickets(days: int) -> str:
    """Tickets created or updated in the last `days` days, newest update first, as JSON."""
    if not 1 <= days <= 30:
        raise ValueError(f"days must be between 1 and 30, got {days}.")
    since = _ts(_TICKETS["as_of"]) - timedelta(days=days)
    tickets = [t for t in _TICKETS["tickets"] if _ts(t["updated_at"]) >= since]
    tickets.sort(key=lambda t: t["updated_at"], reverse=True)
    return _json({"as_of": _TICKETS["as_of"], "days": days, "count": len(tickets), "tickets": tickets})


def get_ticket_thread(ticket_id: str) -> str:
    """The full conversation of one ticket (long: about 5,000 tokens)."""
    path = DATA_DIR / "threads" / f"{ticket_id.strip().upper()}.md"
    if not path.is_file():
        raise ValueError(f"No ticket {ticket_id}.")
    return path.read_text(encoding="utf-8")


def search_help_center(query: str) -> str:
    """Up to 3 matching help articles (id and title), best match first, as JSON."""
    terms = re.findall(r"[a-z0-9.]+", query.lower())

    def score(article: dict[str, Any]) -> int:
        title, keywords, text = article["title"].lower(), " ".join(article["keywords"]), article["text"].lower()
        return sum(3 * (t in title) + 2 * (t in keywords) + (t in text) for t in terms)

    ranked = sorted(((score(a), a["id"], a["title"]) for a in _HELP), key=lambda r: (-r[0], r[1]))
    matches = [{"id": i, "title": title} for s, i, title in ranked if s > 0][:3]
    if not matches:
        return f'No help articles match "{query}".'
    return _json(matches)


def get_help_article(article_id: str) -> str:
    """The full text of one help article."""
    for article in _HELP:
        if article["id"] == article_id.strip().upper():
            return f"{article['id']}: {article['title']}\n\n{article['text']}"
    raise ValueError(f"No help article {article_id}.")


TOOL_FUNCTIONS = {
    "get_recent_tickets": get_recent_tickets,
    "get_ticket_thread": get_ticket_thread,
    "search_help_center": search_help_center,
    "get_help_article": get_help_article,
}


def run_tool(name: str, tool_input: dict[str, Any]) -> str:
    """Run the tool Claude asked for. Raises ValueError for unknown tools or bad input."""
    if name not in TOOL_FUNCTIONS:
        raise ValueError(f"Unknown tool: {name}")
    return TOOL_FUNCTIONS[name](**tool_input)


# ------------------------------------------------------------- documents for the system prompt
def sla_policy() -> str:
    return (DATA_DIR / "sla_policy.md").read_text(encoding="utf-8").strip()


def help_center() -> str:
    """Every help article, as one Markdown document."""
    return "\n\n".join(f"## {a['id']}: {a['title']}\n{a['text']}" for a in _HELP)


def ticket_summary(ticket_id: str) -> str:
    """One ticket's summary (no conversation), as JSON."""
    for ticket in _TICKETS["tickets"]:
        if ticket["id"] == ticket_id:
            return _json(ticket)
    raise ValueError(f"No ticket {ticket_id}.")


def open_ticket_ids(days: int = 7) -> list[str]:
    """The ids of this week's tickets that are not resolved or closed, oldest first."""
    tickets = json.loads(get_recent_tickets(days))["tickets"]
    return sorted(t["id"] for t in tickets if t["status"] not in ("resolved", "closed"))


def everything(days: int = 7) -> str:
    """All the support data at once: the 'load everything up front' approach of step 1."""
    tickets = json.loads(get_recent_tickets(days))["tickets"]
    threads = "\n\n".join(get_ticket_thread(t["id"]) for t in tickets)
    return (f"<sla_policy>\n{sla_policy()}\n</sla_policy>\n\n<help_center>\n{help_center()}\n</help_center>\n\n"
            f"<tickets>\n{_json(tickets)}\n</tickets>\n\n<ticket_threads>\n{threads}\n</ticket_threads>")
