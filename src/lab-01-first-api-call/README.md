# Lab 01: Your first Claude API call

Part of *Claude Platform 101*. In this lab you make your first requests to the Claude
**Messages API**, then build up to a multi-turn chat, streaming, and production-style error
handling.

## Objectives

By the end of this lab you can:

1. Authenticate the SDK and send a request to `POST /v1/messages`.
2. Read a response: its content blocks, `stop_reason` and token `usage`.
3. Steer Claude with a **system prompt**, and trade quality for speed and cost with **effort**.
4. Keep a **multi-turn conversation** going, even though the API is stateless.
5. **Stream** responses for a responsive UX and long outputs.
6. Handle **API errors**, **truncation** and **refusals**.

## Key concepts

| Concept | One-line explanation |
|---------|----------------------|
| `model` | Which Claude model runs the request. Set it with a `## Model` section in the exercise's prompt file, or `CLAUDE_MODEL` in the root `.env` (default `claude-opus-5-5`). |
| `max_tokens` | Hard cap on output length. Hitting it gives `stop_reason: "max_tokens"`. |
| `messages` | The conversation so far: alternating `user` and `assistant` turns. |
| `system` | Instructions that set Claude's role and rules. It goes outside `messages`. |
| `output_config.effort` | `low` → `max`: how hard Claude thinks. The default on Opus 5.5 is `medium`. |
| `thinking` | Opus 5.5 always thinks adaptively. `display: "summarized"` lets you read a summary. |
| `content` blocks | Typed parts of a response (`text`, `thinking`, `tool_use`, ...). Check `.type` before reading. |
| `stop_reason` | Why Claude stopped: `end_turn`, `max_tokens`, `refusal`, `tool_use`, ... |
| `usage` | Input and output token counts. This is what you're billed for. |

## Setup

Set up credentials first (see the root [README](../../README.md#credentials)):
`ant auth login`, or set `ANTHROPIC_API_KEY`.

**Python** (needs [uv](https://docs.astral.sh/uv/))

```bash
cd python
uv sync
```

**TypeScript** (needs Node 20+)

```bash
cd typescript
npm install
```

## Steps

| Step | What you learn | Python | TypeScript |
|------|----------------|--------|------------|
| 1 | Send a request; read the text, stop reason and usage | `uv run 01_hello_claude.py` | `npm run step1` |
| 2 | System prompt; effort `low` vs `high`; thinking summaries | `uv run 02_system_prompt_and_effort.py` | `npm run step2` |
| 3 | Interactive multi-turn chat with conversation history | `uv run 03_multi_turn_chat.py` | `npm run step3` |
| 4 | Stream text as it's generated; get the final message | `uv run 04_streaming.py` | `npm run step4` |
| 5 | Error-handling chain; truncation; refusal fallbacks (beta) | `uv run 05_errors_and_refusals.py` | `npm run step5` |

Read each file's header comment before you run it: it lists what to watch for.

All prompt text lives in [`prompts/`](prompts/), one Markdown file per step (`Exc_01.md` to
`Exc_05.md`) with a `## Section` per prompt, shared by both languages. Edit a system prompt or
question there, with no code change, and re-run the step.

## Exercises

1. **Step 1:** Change the question. Then lower `max_tokens` until `stop_reason` becomes
   `max_tokens`. What does the text look like?
2. **Step 2:** Add `"medium"` and `"max"` to the effort list. Compare the timing, the output
   tokens and the answer quality. When would you pick each one?
3. **Step 2:** Edit the `## System Prompt` section of `prompts/Exc_02.md` so Claude answers only in JSON with the keys
   `bullets` and `question`. How reliable is it? (Lab 2 shows how *structured outputs*
   guarantees the format.)
4. **Step 3:** Print `input_tokens` after each turn and plot it. Why does it grow, and what
   would that cost in a 100-turn conversation?
5. **Step 3:** Add a `/reset` command that clears the history. Ask a question that depends on
   earlier turns before and after a reset.
6. **Step 4:** Time the first token and the full response with streaming, then without it.
   Which number matters for the user experience?
7. **Step 5:** Run with an invalid `ANTHROPIC_API_KEY` and confirm which `except` / `catch`
   branch fires.

## Further reading

- [Messages API reference](https://platform.claude.com/docs/en/api/messages)
- [Models overview](https://platform.claude.com/docs/en/about-claude/models/overview)
- [Streaming](https://platform.claude.com/docs/en/build-with-claude/streaming)
- [Effort](https://platform.claude.com/docs/en/build-with-claude/effort)
- [Refusals and fallbacks](https://platform.claude.com/docs/en/build-with-claude/refusals-and-fallback)
- [Errors](https://platform.claude.com/docs/en/api/errors)
