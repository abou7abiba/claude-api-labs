"""Step 3: prompt caching. Pay full price for the stable part of the prompt once, then reuse it.

Run:  uv run 03_prompt_caching.py

What to notice:
- Three requests, one per unassigned ticket. The system prompt (instructions, SLA policy and
  the whole help center, about 2,000 tokens) is identical each time; only the question changes.
- `cache_control: {"type": "ephemeral"}` on the system block marks the end of the cached
  prefix. Call 1 writes the cache (`cache write`, 1.25x price). Calls 2 and 3 read it
  (`cache read`, 0.1x price on Haiku 5.5, 0.05x on Opus 5.5). The cache lives 5 minutes and
  each hit resets it.
- Caching is a prefix match: tools, then system, then messages. Change one byte in the cached
  part (a timestamp, a reordered tool) and the cache misses. Put what varies last.
- The projection at the end does the math from the lab text: a stable prompt called 100 times
  an hour, with and without caching.
"""

import anthropic
from anthropic.types import TextBlockParam
from dotenv import load_dotenv
from prompts import load_effort, load_model, load_prompt
from tools import help_center, sla_policy, ticket_summary
from usage import Usage, prices_for

load_dotenv()  # loads the repo-root .env if present (optional)
MODEL = load_model("Exc_03")  # "## Model" in prompts/Exc_03.md, else CLAUDE_MODEL in .env
EFFORT = load_effort("Exc_03")  # "## Effort" in prompts/Exc_03.md, else CLAUDE_EFFORT in .env
SYSTEM_PROMPT = load_prompt("Exc_03", "System Prompt")
QUESTION = load_prompt("Exc_03", "Question")
TICKETS = ["SUP-1044", "SUP-1053", "SUP-1057"]  # this week's unassigned tickets
CALLS_PER_HOUR = 100


def main() -> None:
    client = anthropic.Anthropic()
    # The stable prefix: identical bytes on every call. The marker caches everything up to here.
    system: list[TextBlockParam] = [{
        "type": "text",
        "text": f"{SYSTEM_PROMPT}\n\n<sla_policy>\n{sla_policy()}\n</sla_policy>\n\n<help_center>\n{help_center()}\n</help_center>",
        "cache_control": {"type": "ephemeral"},
    }]
    usage = Usage(MODEL)

    print(f"{'call':<16}{'uncached':>10}{'cache write':>13}{'cache read':>12}{'output':>8}")
    for ticket_id in TICKETS:
        response = client.messages.create(
            model=MODEL,
            max_tokens=16000,
            output_config={"effort": EFFORT},
            system=system,
            messages=[{"role": "user", "content": QUESTION.replace("{ticket}", ticket_summary(ticket_id))}],
        )
        call = usage.add(response.usage)
        print(f"{ticket_id:<16}{call['input']:>10,}{call['cache_write']:>13,}{call['cache_read']:>12,}{call['output']:>8,}")
        text = "".join(block.text for block in response.content if block.type == "text")
        print("    " + text.strip().splitlines()[0][:110] if text.strip() else "    (no text)")

    cost, cost_without_cache = usage.cost(), usage.cost_without_cache()
    if cost is None or cost_without_cache is None:
        print(f"\nNo price known for {MODEL}: compare the cache read and cache write columns instead.")
        return
    print(f"\nWith caching:    ${cost:.4f}  on {MODEL}")
    print(f"Without caching: ${cost_without_cache:.4f}  (the same calls, every token at full input price)")

    prefix = max(usage.cache_write, usage.per_call[-1]["cache_read"])
    if prefix == 0:
        print("\nNothing was cached. Is the prefix below the model's minimum cacheable length?")
        return
    p = prices_for(MODEL, prefix)
    assert p is not None  # usage.cost() above already found a price for MODEL
    full = prefix * CALLS_PER_HOUR * p.input / 1_000_000
    cached = (prefix * p.cache_write + prefix * (CALLS_PER_HOUR - 1) * p.cache_read) / 1_000_000
    print(f"\nProjection for the {prefix:,}-token stable prefix at {CALLS_PER_HOUR} calls an hour "
          f"(input only, one cache write, then hits):")
    print(f"  without caching: ${full:.4f}/hour  (${full * 24 * 30:,.2f}/month)")
    print(f"  with caching:    ${cached:.4f}/hour  (${cached * 24 * 30:,.2f}/month)")


if __name__ == "__main__":
    main()
