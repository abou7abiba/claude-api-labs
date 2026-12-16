"""Step 2: the agent loop.

Run:  uv run 02_agent_loop.py

What to notice:
- Step 1 hard-coded two calls. A real task might need zero, one or ten tool calls, and Claude
  decides. So we loop: call Claude; if it asks for tools, run them and send the results back;
  repeat until it stops asking.
- `stop_reason` drives the loop:
    tool_use   -> run the tools and go around again
    end_turn   -> Claude is done; the last message holds the answer
    max_tokens / refusal / anything else -> stop and report it
- A failing tool doesn't crash the loop. Its error goes back to Claude as a `tool_result` with
  `is_error: True`, and Claude decides what to do next.
- MAX_TURNS is a safety net, so a confused agent can't loop (and bill you) forever.
"""

import json

import anthropic
from anthropic.types import MessageParam, ToolResultBlockParam
from dotenv import load_dotenv
from prompts import load_effort, load_model, load_prompt
from tools import load_tools, run_tool

load_dotenv()  # loads the repo-root .env if present (optional)
MODEL = load_model("Exc_02")  # "## Model" in prompts/Exc_02.md, else CLAUDE_MODEL in .env
EFFORT = load_effort("Exc_02")  # "## Effort" in prompts/Exc_02.md, else CLAUDE_EFFORT in .env
SYSTEM_PROMPT = load_prompt("Exc_02", "System Prompt")
QUESTION = load_prompt("Exc_02", "Question")
TOOLS = load_tools("get_weather")
MAX_TURNS = 10


def run_agent(client: anthropic.Anthropic, question: str) -> str:
    messages: list[MessageParam] = [{"role": "user", "content": question}]

    for turn in range(1, MAX_TURNS + 1):
        response = client.messages.create(
            model=MODEL,
            max_tokens=16000,
            output_config={"effort": EFFORT},
            system=SYSTEM_PROMPT,
            tools=TOOLS,
            messages=messages,
        )
        # Always keep Claude's full turn (thinking and tool_use blocks too) in the history.
        messages.append({"role": "assistant", "content": response.content})
        print(f"[turn {turn}] stop_reason = {response.stop_reason}")

        if response.stop_reason != "tool_use":
            break

        # Act: run every tool Claude asked for in this turn.
        results: list[ToolResultBlockParam] = []
        for block in response.content:
            if block.type != "tool_use":
                continue
            print(f"  -> {block.name}({json.dumps(block.input)})")
            try:
                output = run_tool(block.name, block.input)
                results.append({"type": "tool_result", "tool_use_id": block.id, "content": output})
            except Exception as err:  # report the failure to Claude instead of crashing
                output = f"Error: {err}"
                results.append(
                    {"type": "tool_result", "tool_use_id": block.id, "content": output, "is_error": True}
                )
            print(f"  <- {output}")
            print(f"  <- {results}")

        # Observe: hand the results back. All results from one turn go in ONE user message.
        messages.append({"role": "user", "content": results})
    else:
        return f"[stopped: no final answer after {MAX_TURNS} turns]"

    if response.stop_reason == "end_turn":
        return "".join(block.text for block in response.content if block.type == "text")
    return f"[stopped early: stop_reason={response.stop_reason}]"


def main() -> None:
    client = anthropic.Anthropic()
    print(f"USER: {QUESTION}\n")
    answer = run_agent(client, QUESTION)
    print(f"\nCLAUDE: {answer}")


if __name__ == "__main__":
    main()
