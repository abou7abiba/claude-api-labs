"""The lab's tools: their definitions (shared with TypeScript) and their implementations.

Tool *definitions* live in ../prompts/tools.json. They are what Claude sees.
Tool *implementations* live here. They are what your code runs when Claude asks for a tool.
The weather data is fake (../data/weather.json). In a real app this would call a weather API,
a database, or anything else.
"""

import json
from pathlib import Path
from typing import Any, cast

from anthropic.types import ToolParam

LAB_DIR = Path(__file__).resolve().parent.parent
_WEATHER = json.loads((LAB_DIR / "data" / "weather.json").read_text(encoding="utf-8"))


def load_tools(*names: str) -> list[ToolParam]:
    """Return the tool definitions from tools.json: all of them, or only the ones named."""
    tools = cast(list[ToolParam], json.loads((LAB_DIR / "prompts" / "tools.json").read_text(encoding="utf-8")))
    return [t for t in tools if not names or t["name"] in names]


def _lookup(table: str, city: str) -> Any:
    key = city.split(",")[0].strip().lower()  # "Austin, TX" -> "austin"
    if key not in _WEATHER[table]:
        known = ", ".join(c.title() for c in _WEATHER[table])
        raise ValueError(f"No weather data for '{city}'. Known cities: {known}.")
    return _WEATHER[table][key]


def get_weather(city: str) -> str:
    return f"Weather in {city}: {_lookup('current', city)}"


def get_forecast(city: str, days: int) -> str:
    if not 1 <= days <= 3:
        raise ValueError(f"days must be between 1 and 3, got {days}.")
    forecast = _lookup("forecast", city)[:days]
    return f"Forecast for {city}:\n" + "\n".join(f"Day {i}: {day}" for i, day in enumerate(forecast, 1))


TOOL_FUNCTIONS = {"get_weather": get_weather, "get_forecast": get_forecast}


def run_tool(name: str, tool_input: dict[str, Any]) -> str:
    """Run the tool Claude asked for. Raises ValueError for unknown tools or bad input."""
    if name not in TOOL_FUNCTIONS:
        raise ValueError(f"Unknown tool: {name}")
    return TOOL_FUNCTIONS[name](**tool_input)
