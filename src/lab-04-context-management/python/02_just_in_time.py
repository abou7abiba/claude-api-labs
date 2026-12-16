"""Step 2: just-in-time context. Load what the agent needs now; let it pull the rest in.

Run:  uv run 02_just_in_time.py

What to notice:
- This is a design pattern, not an API feature: you decide what goes in the prompt and what
  stays behind a tool. Here only the short SLA policy is in the system prompt. Tickets,
  threads and help articles are reached through four tools.
- Watch which tools Claude calls: typically one thread (SUP-1044) and one or two help
  articles, instead of 18 threads and the whole help center.
- Compare the total tokens and cost with step 1. There are more calls (one per turn), but each
  one is small. The answer should be as good or better, because the context is focused.
- Good tool design makes this work: summaries first (get_recent_tickets, search_help_center),
  details on request (get_ticket_thread, get_help_article).
"""

import json

import anthropic
from anthropic.types import MessageParam, ToolResultBlockParam
from dotenv import load_dotenv
from prompts import load_effort, load_model, load_prompt
from tools import load_tools, run_tool, sla_policy
from usage import Usage

load_dotenv()  # loads the repo-root .env if present (optional)
MODEL = load_model("Exc_02")  # "## Model" in prompts/Exc_02.md, else CLAUDE_MODEL in .env
EFFORT = load_effort("Exc_02")  # "## Effort" in prompts/Exc_02.md, else CLAUDE_EFFORT in .env
SYSTEM_PROMPT = load_prompt("Exc_02", "System Prompt")
QUESTION = load_prompt("Exc_02", "Question")
TOOLS = load_tools()
MAX_TURNS = 10


def main() -> None:
    client = anthropic.Anthropic()
    system = f"{SYSTEM_PROMPT}\n\n<sla_policy>\n{sla_policy()}\n</sla_policy>"  # only what every answer needs
    print(f"System prompt: {len(system):,} characters, plus {len(TOOLS)} tools")
    print(f"USER: {QUESTION}\n")
    messages: list[MessageParam] = [{"role": "user", "content": QUESTION}]
    usage = Usage(MODEL)

    for turn in range(1, MAX_TURNS + 1):
        response = client.messages.create(
            model=MODEL,
            max_tokens=16000,
            output_config={"effort": EFFORT},
            system=system,
            tools=TOOLS,
            messages=messages,
        )
        call = usage.add(response.usage)
        print(f"[turn {turn}] stop_reason = {response.stop_reason}, input tokens = {call['input'] + call['cache_read'] + call['cache_write']:,}")
        messages.append({"role": "assistant", "content": response.content})
        if response.stop_reason != "tool_use":
            break

        results: list[ToolResultBlockParam] = []
        for block in response.content:
            if block.type == "tool_use":
                try:
                    output = run_tool(block.name, block.input)
                    results.append({"type": "tool_result", "tool_use_id": block.id, "content": output})
                    print(f"  -> {block.name}({json.dumps(block.input)})  <- {len(output):,} characters loaded")
                except Exception as err:  # report the failure to Claude instead of crashing
                    results.append({"type": "tool_result", "tool_use_id": block.id, "content": f"Error: {err}", "is_error": True})
                    print(f"  -> {block.name}({json.dumps(block.input)})  <- Error: {err}")
        messages.append({"role": "user", "content": results})
    else:
        print(f"[stopped: no final answer after {MAX_TURNS} turns]")
        return

    print("\nCLAUDE:\n" + "".join(block.text for block in response.content if block.type == "text"))
    print(f"\nJust in time: {usage.summary()}")


if __name__ == "__main__":
    main()
