"""Step 4: let the SDK run the loop with the tool runner (beta).

Run:  uv run 04_tool_runner.py

What to notice:
- `client.beta.messages.tool_runner(...)` runs the same loop you wrote in step 2: call Claude,
  run the requested tools, send the results back, and repeat until Claude stops asking.
- You hand it *runnable* tools (a definition plus the function to call) instead of plain
  definitions. Here they are built from the same tools.json and the same Python functions.
- Each iteration yields one assistant message, so you can still watch every turn.
- Use the runner when the default loop is all you need. Write the loop yourself (step 2) when
  you need control inside it: asking a human before a tool runs, custom logging, stopping on
  your own conditions, and so on.
"""

import json

import anthropic
from anthropic import beta_tool
from dotenv import load_dotenv
from prompts import load_effort, load_model, load_prompt
from tools import TOOL_FUNCTIONS, load_tools

load_dotenv()  # loads the repo-root .env if present (optional)
MODEL = load_model("Exc_04")  # "## Model" in prompts/Exc_04.md, else CLAUDE_MODEL in .env
EFFORT = load_effort("Exc_04")  # "## Effort" in prompts/Exc_04.md, else CLAUDE_EFFORT in .env
SYSTEM_PROMPT = load_prompt("Exc_04", "System Prompt")
QUESTION = load_prompt("Exc_04", "Question")

# Pair each definition from tools.json with the Python function that implements it.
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
        tools=RUNNABLE_TOOLS,
        messages=[{"role": "user", "content": QUESTION}],
    )

    final = None
    for turn, message in enumerate(runner, 1):  # one assistant message per turn
        print(f"[turn {turn}] stop_reason = {message.stop_reason}")
        for block in message.content:
            if block.type == "thinking" and block.thinking:
                print(f"  Thinking: {block.thinking}")
            elif block.type == "tool_use":
                print(f"  -> {block.name}({json.dumps(block.input)})  (the runner runs it for you)")
        final = message

    if final is not None:
        print("\nCLAUDE: " + "".join(block.text for block in final.content if block.type == "text"))


if __name__ == "__main__":
    main()
