"""Step 4: server-side compaction. A long triage session that outgrows its context.

Run:  uv run 04_compaction.py

What to notice:
- One conversation triages every open ticket of the week, one after another. Each ticket's
  thread is about 5,000 tokens, so the context grows by that much per ticket.
- `context_management={"edits": [{"type": "compact_20260112", "trigger": ...}]}` (beta
  `compact-2026-01-12`) lets the server summarize old turns when the input passes the trigger.
  The trigger here is 50,000 tokens, the minimum (the default is 150,000).
- When it fires, the response starts with a `compaction` block. Append `response.content` as
  usual: on later requests the API ignores everything before that block. Watch the context
  size drop after the COMPACTION line, while your `messages` list keeps growing.
- The Final Question asks about every ticket of the session. The early ones are only in the
  summary now: check what survived and what didn't.
- Top-level `cache_control` caches the conversation so far, so each new request pays full
  price only for what it adds. Compaction and caching work together.
- Cost: about 25 API calls and ~600,000 input tokens, mostly cache reads. Exc_04.md
  sets the model (Haiku 5.5) and effort (low) to keep it cheap.
"""

import json

import anthropic
from anthropic.types.beta import BetaCompact20260112EditParam, BetaMessageParam, BetaToolResultBlockParam
from dotenv import load_dotenv
from prompts import load_effort, load_model, load_prompt, load_prompts
from tools import load_tools, open_ticket_ids, run_tool
from usage import Usage

load_dotenv()  # loads the repo-root .env if present (optional)
MODEL = load_model("Exc_04")  # "## Model" in prompts/Exc_04.md, else CLAUDE_MODEL in .env
EFFORT = load_effort("Exc_04")  # "## Effort" in prompts/Exc_04.md, else CLAUDE_EFFORT in .env
SYSTEM_PROMPT = load_prompt("Exc_04", "System Prompt")
TRIAGE_REQUEST = load_prompt("Exc_04", "Triage Request")
FINAL_QUESTION = load_prompt("Exc_04", "Final Question")
# Optional: replaces (not extends) the default summarization prompt.
INSTRUCTIONS = next((v for k, v in load_prompts("Exc_04").items() if k.lower() == "compaction instructions"), None)
TOOLS = load_tools("get_ticket_thread")
TRIGGER_TOKENS = 50_000  # the minimum allowed value

COMPACT: BetaCompact20260112EditParam = {
    "type": "compact_20260112",
    "trigger": {"type": "input_tokens", "value": TRIGGER_TOKENS},
}
if INSTRUCTIONS:
    COMPACT["instructions"] = INSTRUCTIONS


def main() -> None:
    client = anthropic.Anthropic()
    messages: list[BetaMessageParam] = []
    usage = Usage(MODEL)
    compactions = 0
    requests = [TRIAGE_REQUEST.replace("{ticket_id}", t) for t in open_ticket_ids()] + [FINAL_QUESTION]
    print(f"Triage session: {len(requests) - 1} tickets, compaction trigger at {TRIGGER_TOKENS:,} input tokens\n")

    for request in requests:
        print(f"USER: {request.splitlines()[0]}")
        messages.append({"role": "user", "content": request})
        while True:  # the agent loop for this request
            response = client.beta.messages.create(
                betas=["compact-2026-01-12"],
                model=MODEL,
                max_tokens=16000,
                output_config={"effort": EFFORT},
                system=SYSTEM_PROMPT,
                tools=TOOLS,
                cache_control={"type": "ephemeral"},  # cache the growing conversation
                context_management={"edits": [COMPACT]},
                messages=messages,
            )
            call = usage.add(response.usage)
            context = call["input"] + call["cache_write"] + call["cache_read"]
            print(f"  context {context:>7,} tokens | {len(messages):>3} messages kept client-side | stop_reason = {response.stop_reason}")

            for block in response.content:
                if block.type == "compaction":
                    compactions += 1
                    summary = block.content or "(no summary: compaction failed, the earlier messages are kept)"
                    print(f"  *** COMPACTION #{compactions}: earlier turns replaced by a {len(summary):,}-character summary:")
                    print("      " + summary[:300].replace("\n", " ") + ("..." if len(summary) > 300 else ""))
            for it in response.usage.iterations or []:
                if it.type == "compaction":  # not included in the top-level usage
                    usage.add(it)
                    print(f"      (summarizing cost {it.input_tokens + it.cache_read_input_tokens:,} input + {it.output_tokens:,} output tokens)")

            messages.append({"role": "assistant", "content": response.content})  # keeps the compaction block
            if response.stop_reason != "tool_use":
                break
            results: list[BetaToolResultBlockParam] = []
            for block in response.content:
                if block.type == "tool_use":
                    try:
                        output = run_tool(block.name, block.input)
                        results.append({"type": "tool_result", "tool_use_id": block.id, "content": output})
                    except Exception as err:
                        output = f"Error: {err}"
                        results.append({"type": "tool_result", "tool_use_id": block.id, "content": output, "is_error": True})
                    print(f"  -> {block.name}({json.dumps(block.input)})  <- {len(output):,} characters")
            messages.append({"role": "user", "content": results})

        text = "".join(block.text for block in response.content if block.type == "text").strip()
        print(f"CLAUDE: {text}\n")

    print(f"Compactions: {compactions}. Session total: {usage.summary()}")


if __name__ == "__main__":
    main()
