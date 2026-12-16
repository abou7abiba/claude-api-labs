"""Step 3: a multi-turn chat in the terminal.

Run:  uv run 03_multi_turn_chat.py      (type 'exit' or press Enter on an empty line to quit)

What to notice:
- The API is stateless. You send the whole conversation every time.
- Turns alternate between user and assistant. Append the assistant's full `response.content`
  (thinking blocks included), not just its text, so the next turn sees the history exactly as
  Claude produced it.
- Input tokens grow each turn because the history grows.
"""

import anthropic
from anthropic.types import MessageParam
from dotenv import load_dotenv
from prompts import load_effort, load_model, load_prompt

load_dotenv()  # loads the repo-root .env if present (optional)
MODEL = load_model("Exc_03")  # "## Model" in prompts/Exc_03.md, else CLAUDE_MODEL in .env
EFFORT = load_effort("Exc_03")  # "## Effort" in prompts/Exc_03.md, else CLAUDE_EFFORT in .env
SYSTEM_PROMPT = load_prompt("Exc_03", "System Prompt")


def main() -> None:
    client = anthropic.Anthropic()
    history: list[MessageParam] = []

    print("Chat with Claude. Type 'exit' to quit.\n")
    while True:
        user_text = input("you> ").strip()
        if user_text in ("", "exit", "quit"):
            break

        history.append({"role": "user", "content": user_text})
        response = client.messages.create(
            model=MODEL,
            max_tokens=16000,
            output_config={"effort": EFFORT},
            system=SYSTEM_PROMPT,
            messages=history,
        )
        history.append({"role": "assistant", "content": response.content})

        reply = "".join(block.text for block in response.content if block.type == "text")
        print(f"claude> {reply}")
        print(f"        [turn {len(history) // 2}: {response.usage.input_tokens} in / "
              f"{response.usage.output_tokens} out]\n")


if __name__ == "__main__":
    main()
