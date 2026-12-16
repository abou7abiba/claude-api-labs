"""Step 1: the baseline. Load everything up front, in the system prompt.

Run:  uv run 01_everything_upfront.py

What to notice:
- The system prompt carries the SLA policy, the whole help center, and every ticket of the
  week with its full conversation: 70,000 tokens or more. No tools are needed.
- The question is about one ticket. Almost everything you sent is irrelevant to it, and you
  pay for all of it on every call. Look at the token count and the cost.
- More context is not better context: the one fact that matters (all three admins locked out
  at once) is buried among 18 threads of pasted logs.
- Keep the numbers. Step 2 asks the same question and loads only what it needs.
"""

import anthropic
from dotenv import load_dotenv
from prompts import load_effort, load_model, load_prompt
from tools import everything
from usage import Usage

load_dotenv()  # loads the repo-root .env if present (optional)
MODEL = load_model("Exc_01")  # "## Model" in prompts/Exc_01.md, else CLAUDE_MODEL in .env
EFFORT = load_effort("Exc_01")  # "## Effort" in prompts/Exc_01.md, else CLAUDE_EFFORT in .env
SYSTEM_PROMPT = load_prompt("Exc_01", "System Prompt")
QUESTION = load_prompt("Exc_01", "Question")


def main() -> None:
    client = anthropic.Anthropic()
    system = f"{SYSTEM_PROMPT}\n\n{everything()}"  # everything, whether it is needed or not
    print(f"System prompt: {len(system):,} characters")
    print(f"USER: {QUESTION}\n")

    response = client.messages.create(
        model=MODEL,
        max_tokens=16000,
        output_config={"effort": EFFORT},
        system=system,
        messages=[{"role": "user", "content": QUESTION}],
    )
    usage = Usage(MODEL)
    usage.add(response.usage)

    if response.stop_reason != "end_turn":
        print(f"[stop_reason = {response.stop_reason}]")
    print("CLAUDE:\n" + "".join(block.text for block in response.content if block.type == "text"))
    print(f"\nEverything up front: {usage.summary()}")


if __name__ == "__main__":
    main()
