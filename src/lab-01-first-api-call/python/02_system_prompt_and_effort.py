"""Step 2: shape the response with a system prompt, effort and thinking display.

Run:  uv run 02_system_prompt_and_effort.py

What to notice:
- `system` sets the role, tone and rules. It sits outside the `messages` list.
- `output_config.effort` (low | medium | high | xhigh | max) trades depth for tokens and
  latency. The default on claude-opus-5-5 is "medium".
- On claude-opus-5-5 Claude always thinks before it answers (adaptive thinking). By default the
  thinking text comes back empty. `display: "summarized"` returns a readable summary of it.
"""

import time
from typing import Literal

import anthropic
from dotenv import load_dotenv
from prompts import load_model, load_prompt

load_dotenv()  # loads the repo-root .env if present (optional)
MODEL = load_model("Exc_02")  # "## Model" in prompts/Exc_02.md, else CLAUDE_MODEL in .env

SYSTEM_PROMPT = load_prompt("Exc_02", "System Prompt")
QUESTION = load_prompt("Exc_02", "Question")


Effort = Literal["low", "medium", "high", "xhigh", "max"]


def ask(client: anthropic.Anthropic, effort: Effort) -> None:
    started = time.perf_counter()
    response = client.messages.create(
        model=MODEL,
        max_tokens=16000,
        system=SYSTEM_PROMPT,
        thinking={"type": "adaptive", "display": "summarized"},
        output_config={"effort": effort},
        messages=[{"role": "user", "content": QUESTION}],
    )
    elapsed = time.perf_counter() - started

    print(f"\n===== effort={effort}  ({elapsed:.1f}s, {response.usage.output_tokens} output tokens) =====")
    for block in response.content:
        if block.type == "thinking" and block.thinking:
            print(f"[thinking summary]\n{block.thinking}\n")
        elif block.type == "text":
            print(block.text)


def main() -> None:
    client = anthropic.Anthropic()
    efforts: list[Effort] = ["low", "high"]
    for effort in efforts:
        ask(client, effort)


if __name__ == "__main__":
    main()
