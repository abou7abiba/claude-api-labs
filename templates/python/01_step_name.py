"""Step 1: <what this step teaches>.

Run:  uv run 01_step_name.py

What to notice:
- <key point 1>
- <key point 2>
"""

import os

import anthropic
from dotenv import load_dotenv
from prompts import load_effort, load_prompt

load_dotenv()  # loads the repo-root .env if present (optional)
MODEL = os.environ.get("CLAUDE_MODEL") or "claude-opus-5-5"  # set CLAUDE_MODEL in .env to switch models
EFFORT = load_effort("Exc_01")  # "## Effort" in prompts/Exc_01.md, else CLAUDE_EFFORT in .env
SYSTEM_PROMPT = load_prompt("Exc_01", "System Prompt")
QUESTION = load_prompt("Exc_01", "Question")


def main() -> None:
    client = anthropic.Anthropic()

    response = client.messages.create(
        model=MODEL,
        max_tokens=16000,
        output_config={"effort": EFFORT},
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": QUESTION}],
    )
    for block in response.content:
        if block.type == "text":
            print(block.text)


if __name__ == "__main__":
    main()
