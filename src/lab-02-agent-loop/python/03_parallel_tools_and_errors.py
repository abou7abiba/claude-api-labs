"""Step 3: several tools, parallel calls and failing tools, all in the same loop.

Run:  uv run 03_parallel_tools_and_errors.py

What to notice:
- Claude now has two tools (`get_weather` for today, `get_forecast` for the coming days). It
  picks between them using their descriptions in prompts/tools.json.
- When lookups don't depend on each other, Claude asks for several in ONE turn (parallel tool
  use). Run them all, then return every result together in a single user message.
- Denver isn't in the fake data, so that call fails. The loop sends the error back with
  `is_error: True`, and Claude works around the missing data instead of the program crashing.
- The loop code is the same as step 2's. Only the tools and the prompt changed. Most agent
  behaviour comes from the tools and the prompt, not the loop.
"""

import json

import anthropic
from anthropic.types import MessageParam, ToolResultBlockParam
from dotenv import load_dotenv
from prompts import load_effort, load_model, load_prompt
from tools import load_tools, run_tool

load_dotenv()  # loads the repo-root .env if present (optional)
MODEL = load_model("Exc_03")  # "## Model" in prompts/Exc_03.md, else CLAUDE_MODEL in .env
EFFORT = load_effort("Exc_03")  # "## Effort" in prompts/Exc_03.md, else CLAUDE_EFFORT in .env
SYSTEM_PROMPT = load_prompt("Exc_03", "System Prompt")
QUESTION = load_prompt("Exc_03", "Question")
TOOLS = load_tools()  # every tool in tools.json
MAX_TURNS = 10


def run_agent(client: anthropic.Anthropic, question: str) -> str:
    messages: list[MessageParam] = [{"role": "user", "content": question}]
    total_tool_calls = 0

    for turn in range(1, MAX_TURNS + 1):
        response = client.messages.create(
            model=MODEL,
            max_tokens=16000,
            output_config={"effort": EFFORT},
            system=SYSTEM_PROMPT,
            tools=TOOLS,
            messages=messages,
        )
        messages.append({"role": "assistant", "content": response.content})

        tool_uses = [block for block in response.content if block.type == "tool_use"]
        print(f"[turn {turn}] stop_reason = {response.stop_reason}, tool calls this turn = {len(tool_uses)}")
        if response.stop_reason != "tool_use":
            break

        results: list[ToolResultBlockParam] = []
        for block in tool_uses:
            total_tool_calls += 1
            print(f"  -> {block.name}({json.dumps(block.input)})")
            try:
                output = run_tool(block.name, block.input)
                results.append({"type": "tool_result", "tool_use_id": block.id, "content": output})
                print("  <- " + output.replace("\n", "\n     "))
            except Exception as err:
                output = f"Error: {err}"
                results.append(
                    {"type": "tool_result", "tool_use_id": block.id, "content": output, "is_error": True}
                )
                print(f"  <- [is_error] {output}")

        messages.append({"role": "user", "content": results})  # ALL results, ONE message
    else:
        return f"[stopped: no final answer after {MAX_TURNS} turns]"

    print(f"\n[{turn} turns, {total_tool_calls} tool calls]")
    if response.stop_reason == "end_turn":
        return "".join(block.text for block in response.content if block.type == "text")
    return f"[stopped early: stop_reason={response.stop_reason}]"


def main() -> None:
    client = anthropic.Anthropic()
    print(f"USER: {QUESTION}\n")
    answer = run_agent(client, QUESTION)
    print(f"\nCLAUDE:\n{answer}")


if __name__ == "__main__":
    main()
