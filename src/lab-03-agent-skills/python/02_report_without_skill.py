"""Step 2: the baseline. Claude writes the report with the ticket tool only, and no skill.

Run:  uv run 02_report_without_skill.py

What to notice:
- This is the agent loop from Lab 02: Claude calls get_recent_tickets, your code runs it, and
  Claude writes a report from the result.
- Claude has the data, but not your team's know-how: it doesn't know your SLA targets, your
  escalation rules or your report format. So it guesses, and the report changes from run to
  run. Run it twice and compare.
- Keep this output. Step 3 asks the same question with the same prompts, plus the skill.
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
TOOLS = load_tools()
MAX_TURNS = 10


def main() -> None:
    client = anthropic.Anthropic()
    print(f"USER: {QUESTION}\n")
    messages: list[MessageParam] = [{"role": "user", "content": QUESTION}]
    input_tokens = output_tokens = 0

    for turn in range(1, MAX_TURNS + 1):
        response = client.messages.create(
            model=MODEL,
            max_tokens=16000,
            output_config={"effort": EFFORT},
            thinking={"type": "adaptive", "display": "summarized"},
            system=SYSTEM_PROMPT,
            tools=TOOLS,
            messages=messages,
        )
        input_tokens += response.usage.input_tokens
        output_tokens += response.usage.output_tokens
        print(f"[turn {turn}] stop_reason = {response.stop_reason}")
        messages.append({"role": "assistant", "content": response.content})

        if response.stop_reason != "tool_use":
            break

        results: list[ToolResultBlockParam] = []
        for block in response.content:
            if block.type == "thinking" and block.thinking:
                print(f"  Thinking: {block.thinking}")
            elif block.type == "tool_use":
                print(f"  -> {block.name}({json.dumps(block.input)})")
                try:
                    output = run_tool(block.name, block.input)
                    results.append({"type": "tool_result", "tool_use_id": block.id, "content": output})
                    print(f"  <- {json.loads(output)['count']} tickets")
                except Exception as err:  # report the failure to Claude instead of crashing
                    results.append({"type": "tool_result", "tool_use_id": block.id, "content": f"Error: {err}", "is_error": True})
                    print(f"  <- Error: {err}")
        messages.append({"role": "user", "content": results})
    else:
        print(f"[stopped: no final answer after {MAX_TURNS} turns]")
        return

    print("\nCLAUDE:\n" + "".join(block.text for block in response.content if block.type == "text"))
    print(f"\nTokens: {input_tokens} in, {output_tokens} out")


if __name__ == "__main__":
    main()
