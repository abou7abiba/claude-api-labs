"""Step 5: add a server tool (web search) as a fallback for cities your own tools don't know.

Run:  uv run 05_web_search_fallback.py

What to notice:
- `web_search` is a *server tool*: Anthropic runs it during the API call. Your code only adds
  its definition to `tools`. There is no function to write and nothing for the runner to run.
- In the output, your tools show as `tool_use` (the runner runs them), and web search shows as
  `server_tool_use` followed by a `web_search_tool_result`, both inside the same response.
- The order (your tools first, web search only after "No weather data") comes from the system
  prompt in Exc_05.md. You can't force it with `tool_choice`, so the script checks afterwards
  whether Claude followed it.
- Compare with step 4: without web search, an unknown city only gets a tool error. Here,
  Denver (missing from data/weather.json on purpose) gets real data and cited sources.
- Web search must be enabled for your organization in the Claude Console, and every search is
  billed on top of tokens. `max_uses` caps the number of searches per request.
"""

import json

import anthropic
from anthropic import beta_tool
from anthropic.types.beta import BetaWebSearchTool20260318Param
from dotenv import load_dotenv
from prompts import load_effort, load_model, load_prompt
from tools import TOOL_FUNCTIONS, load_tools

load_dotenv()  # loads the repo-root .env if present (optional)
MODEL = load_model("Exc_05")  # "## Model" in prompts/Exc_05.md, else CLAUDE_MODEL in .env
EFFORT = load_effort("Exc_05")  # "## Effort" in prompts/Exc_05.md, else CLAUDE_EFFORT in .env
SYSTEM_PROMPT = load_prompt("Exc_05", "System Prompt")
QUESTION = load_prompt("Exc_05", "Question")

# Your own tools, as in step 4: run by the runner, on your machine.
RUNNABLE_TOOLS = [
    beta_tool(
        TOOL_FUNCTIONS[tool["name"]],
        name=tool["name"],
        description=tool.get("description"),
        input_schema=dict(tool["input_schema"]),
        strict=tool.get("strict"),
    )
    for tool in load_tools("get_weather", "get_forecast")
]

# The server tool: a definition only. Anthropic runs the searches.
WEB_SEARCH: BetaWebSearchTool20260318Param = {
    "type": "web_search_20260318",
    "name": "web_search",
    "max_uses": 3,
}


def main() -> None:
    client = anthropic.Anthropic()
    print(f"USER: {QUESTION}\n")

    runner = client.beta.messages.tool_runner(
        model=MODEL,
        max_tokens=16000,
        output_config={"effort": EFFORT},
        # Thinking text is omitted by default; "summarized" returns a readable summary of it.
        thinking={"type": "adaptive", "display": "summarized"},
        system=SYSTEM_PROMPT,
        tools=[*RUNNABLE_TOOLS, WEB_SEARCH],
        messages=[{"role": "user", "content": QUESTION}],
    )

    first_local_turn: int | None = None  # first turn that called get_weather / get_forecast
    first_search_turn: int | None = None  # first turn that searched the web
    final = None
    for turn, message in enumerate(runner, 1):  # one assistant message per turn
        print(f"[turn {turn}] stop_reason = {message.stop_reason}")
        for block in message.content:
            if block.type == "thinking" and block.thinking:
                print(f"  Thinking: {block.thinking}")
            elif block.type == "tool_use":
                first_local_turn = first_local_turn or turn
                print(f"  -> {block.name}({json.dumps(block.input)})  (your tool: the runner runs it)")
            elif block.type == "server_tool_use":
                first_search_turn = first_search_turn or turn
                print(f"  -> {block.name}({json.dumps(block.input)})  (server tool: Anthropic runs it)")
            elif block.type == "web_search_tool_result":
                if isinstance(block.content, list):
                    for result in block.content[:3]:
                        print(f"     <- {result.title}  {result.url}")
                else:
                    print(f"     <- search error: {block.content.error_code}")
        final = message

    if final is None:
        return
    print("\nCLAUDE: " + "".join(block.text for block in final.content if block.type == "text"))

    sources = {
        citation.url
        for block in final.content
        if block.type == "text"
        for citation in block.citations or []
        if citation.type == "web_search_result_location"
    }
    if sources:
        print("\nSources:\n" + "\n".join(f"  {url}" for url in sorted(sources)))

    # Did Claude follow the rule "your tools first, web search only as a fallback"?
    print("\nOrder check:")
    if first_search_turn is None:
        print("  Claude did not search the web.")
    elif first_local_turn is not None and first_local_turn < first_search_turn:
        print(f"  OK: weather/forecast tools first (turn {first_local_turn}), web search later (turn {first_search_turn}).")
    else:
        print(f"  NOT FOLLOWED: Claude searched the web in turn {first_search_turn} before your tools answered.")


if __name__ == "__main__":
    main()
