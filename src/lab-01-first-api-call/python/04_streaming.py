"""Step 4: stream the response as Claude writes it.

Run:  uv run 04_streaming.py

What to notice:
- Streaming shows output token by token. Users see progress right away.
- Use streaming for long outputs or large max_tokens: it avoids HTTP timeouts.
- `get_final_message()` returns the same Message object a non-streaming call would.
"""

import anthropic
from dotenv import load_dotenv
from prompts import load_effort, load_model, load_prompt

load_dotenv()  # loads the repo-root .env if present (optional)
MODEL = load_model("Exc_04")  # "## Model" in prompts/Exc_04.md, else CLAUDE_MODEL in .env
EFFORT = load_effort("Exc_04")  # "## Effort" in prompts/Exc_04.md, else CLAUDE_EFFORT in .env
QUESTION = load_prompt("Exc_04", "Question")


def main() -> None:
    client = anthropic.Anthropic()

    with client.messages.stream(
        model=MODEL,
        max_tokens=64000,
        output_config={"effort": EFFORT},
        messages=[
            {"role": "user", "content": QUESTION},
        ],
    ) as stream:
        for text in stream.text_stream:
            print(text, end="", flush=True)
        final = stream.get_final_message()

    print("\n\n--- final message ---")
    print(f"stop_reason:   {final.stop_reason}")
    print(f"output tokens: {final.usage.output_tokens}")


if __name__ == "__main__":
    main()
