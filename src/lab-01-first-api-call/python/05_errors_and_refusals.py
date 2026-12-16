"""Step 5: handle errors, stop reasons and refusals the way production code does.

Run:  uv run 05_errors_and_refusals.py

What to notice:
- Catch errors from the most specific to the most general, so you know which failure it was.
  The SDK already retries rate limits, overloads and connection errors (2 retries by default),
  so you don't need your own retry loop.
- A successful (HTTP 200) response can still be incomplete. Check `stop_reason`:
    end_turn   -> Claude finished
    max_tokens -> the output was cut off at your limit
    refusal    -> a safety classifier declined the request
- Server-side fallbacks (beta): with `fallbacks="default"`, a refused request is re-run on a
  suitable fallback model inside the same call.
"""

import anthropic
from dotenv import load_dotenv
from prompts import load_effort, load_model, load_prompt

load_dotenv()  # loads the repo-root .env if present (optional)
MODEL = load_model("Exc_05")  # "## Model" in prompts/Exc_05.md, else CLAUDE_MODEL in .env
EFFORT = load_effort("Exc_05")  # "## Effort" in prompts/Exc_05.md, else CLAUDE_EFFORT in .env
TRUNCATION_QUESTION = load_prompt("Exc_05", "Truncation Question")
ERROR_QUESTION = load_prompt("Exc_05", "Error Question")
FALLBACK_QUESTION = load_prompt("Exc_05", "Fallback Question")


def describe_stop(response) -> None:
    match response.stop_reason:
        case "end_turn":
            print("Completed normally.")
        case "max_tokens":
            print("Truncated: raise max_tokens or ask for a shorter answer.")
        case "refusal":
            details = response.stop_details
            print(f"Refused (category: {details.category if details else 'n/a'}).")
        case other:
            print(f"Stopped with: {other}")


def main() -> None:
    client = anthropic.Anthropic()

    # 1) Force a truncation: max_tokens is far too small for the request.
    print("== 1. Truncated response ==")
    response = client.messages.create(
        model=MODEL,
        max_tokens=50,
        output_config={"effort": EFFORT},
        messages=[{"role": "user", "content": TRUNCATION_QUESTION}],
    )
    describe_stop(response)

    # 2) Trigger an API error on purpose: this model id does not exist.
    print("\n== 2. API error handling ==")
    try:
        client.messages.create(
            model="claude-does-not-exist",
            max_tokens=100,
            output_config={"effort": EFFORT},
            messages=[{"role": "user", "content": ERROR_QUESTION}],
        )
    except anthropic.AuthenticationError:
        print("401: check ANTHROPIC_API_KEY or run `ant auth login`.")
    except anthropic.NotFoundError as err:
        print(f"404 not found: {err.message}")
    except anthropic.BadRequestError as err:
        print(f"400 bad request: {err.message}")
    except anthropic.RateLimitError:
        print("429: rate limited, even after the SDK's automatic retries.")
    except anthropic.APIStatusError as err:
        print(f"Other API error {err.status_code}: {err.message}")
    except anthropic.APIConnectionError:
        print("Network problem: could not reach the API.")

    # 3) Opt in to server-side refusal fallbacks (beta endpoint + beta flag).
    print("\n== 3. Request with refusal fallbacks enabled ==")
    response = client.beta.messages.create(
        model=MODEL,
        max_tokens=16000,
        output_config={"effort": EFFORT},
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
        messages=[{"role": "user", "content": FALLBACK_QUESTION}],
    )
    for block in response.content:
        if block.type == "fallback":
            print(f"{block.from_.model} declined; {block.to.model} continued.")
        elif block.type == "text":
            print(block.text)
    print(f"Served by: {response.model}")
    describe_stop(response)


if __name__ == "__main__":
    main()
