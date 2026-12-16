"""Step 1: your first request to the Claude Messages API.

Run:  uv run 01_hello_claude.py

What to notice:
- One endpoint, POST /v1/messages, takes a model, max_tokens and a list of messages.
- The response's `content` is a list of typed blocks. Read `.text` only from "text" blocks.
- `stop_reason` tells you why Claude stopped, and `usage` tells you what you were billed for.
"""

import anthropic
from dotenv import load_dotenv
from prompts import load_effort, load_model, load_prompt

load_dotenv()  # loads the repo-root .env if present (optional)
MODEL = load_model("Exc_01")  # "## Model" in prompts/Exc_01.md, else CLAUDE_MODEL in .env
EFFORT = load_effort("Exc_01")  # "## Effort" in prompts/Exc_01.md, else CLAUDE_EFFORT in .env
QUESTION = load_prompt("Exc_01", "Question")


def main() -> None:
    client = anthropic.Anthropic()  # credentials: ANTHROPIC_API_KEY or `ant auth login`

    response = client.messages.create(
        model=MODEL,
        max_tokens=16000,
        output_config={"effort": EFFORT},
        messages=[
            {"role": "user", "content": QUESTION},
        ],
    )

    # response.content can hold several block types (text, thinking, tool_use, ...).
    for block in response.content:
        if block.type == "text":
            print(block.text)

    print("\n--- response metadata ---")
    print(f"id:            {response.id}")
    print(f"model:         {response.model}")
    print(f"stop_reason:   {response.stop_reason}")
    print(f"input tokens:  {response.usage.input_tokens}")
    print(f"output tokens: {response.usage.output_tokens}")
    print(f"block types:   {[block.type for block in response.content]}")


if __name__ == "__main__":
    main()
