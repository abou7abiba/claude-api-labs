"""Step 1: the anatomy of a tool call, done by hand.

Run:  uv run 01_tool_call_anatomy.py

What to notice:
- `tools` tells Claude what it *can* do: a name, a description and a JSON schema for each tool.
- Claude does not run the tool. It answers with stop_reason "tool_use" and a `tool_use` block
  that says which tool to call, with which input, plus an `id`.
- Your code runs the tool, then sends the output back as a `tool_result` block (in a user
  message) with the same `tool_use_id`. Claude reads the result and writes the final answer.
- That is two API calls for one question: act, look at the result, then answer.
"""

import json

import anthropic
from anthropic.types import MessageParam, ToolResultBlockParam
from dotenv import load_dotenv
from prompts import load_effort, load_model, load_prompt
from tools import load_tools, run_tool

load_dotenv()  # loads the repo-root .env if present (optional)
MODEL = load_model("Exc_01")  # "## Model" in prompts/Exc_01.md, else CLAUDE_MODEL in .env
EFFORT = load_effort("Exc_01")  # "## Effort" in prompts/Exc_01.md, else CLAUDE_EFFORT in .env
QUESTION = load_prompt("Exc_01", "Question")
TOOLS = load_tools("get_weather")


def main() -> None:
    client = anthropic.Anthropic()
    messages: list[MessageParam] = [{"role": "user", "content": QUESTION}]

    # --- Call 1: Claude decides it needs a tool -------------------------------------------
    print(f"USER: {QUESTION}\n")
    first = client.messages.create(model=MODEL, max_tokens=16000, output_config={"effort": EFFORT}, tools=TOOLS, messages=messages)
    print(f"[call 1] stop_reason = {first.stop_reason}")
    print(f"[call 1] block types = {[block.type for block in first.content]}")

    tool_uses = [block for block in first.content if block.type == "tool_use"]
    if not tool_uses:
        print("\nClaude answered without a tool:")
        print("".join(block.text for block in first.content if block.type == "text"))
        return

    # --- Your code acts: run each requested tool -------------------------------------------
    results: list[ToolResultBlockParam] = []
    for tool_use in tool_uses:
        print(f"\n[tool_use] id    = {tool_use.id}")
        print(f"[tool_use] name  = {tool_use.name}")
        print(f"[tool_use] input = {json.dumps(tool_use.input)}")
        output = run_tool(tool_use.name, tool_use.input)
        print(f"[tool_result]      {output}")
        results.append({"type": "tool_result", "tool_use_id": tool_use.id, "content": output})

    # --- Call 2: send the results back; Claude writes the answer ----------------------------
    messages.append({"role": "assistant", "content": first.content})  # Claude's turn, unchanged
    messages.append({"role": "user", "content": results})  # tool results go in a *user* turn

    second = client.messages.create(model=MODEL, max_tokens=16000, output_config={"effort": EFFORT}, tools=TOOLS, messages=messages)
    print(f"\n[call 2] stop_reason = {second.stop_reason}\n")
    print("CLAUDE: " + "".join(block.text for block in second.content if block.type == "text"))


if __name__ == "__main__":
    main()
