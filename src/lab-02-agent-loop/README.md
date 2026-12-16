# Lab 02: The agent loop

> You've made API calls, but a single call only returns one response. If you want to automate
> a workflow, Claude needs to act, look at the result, decide what's next, and keep going. That
> pattern is what people mean when they talk about agentic workflows.

In this lab you give Claude a tool, watch it ask to use that tool, run the tool yourself, and
feed the result back. Then you wrap that round trip in a loop, and you have an agent.

## Objectives

By the end of this lab you can:

1. Describe a tool to Claude with a name, a description and a JSON schema.
2. Explain the tool-call round trip: `tool_use` → your code runs the tool → `tool_result`.
3. Write the **agent loop**: keep calling Claude until it stops asking for tools.
4. Handle **parallel tool calls** and **failing tools** without crashing the loop.
5. Use the SDK's **tool runner** to run the loop for you, and know when to write your own loop.

## Key concepts

| Concept | One-line explanation |
|---------|----------------------|
| `tools` | The tools Claude may ask for. Claude never runs them; your code does. |
| `description` | How Claude decides *when* to use a tool. Write it like a prompt. |
| `input_schema` | JSON Schema for the tool's arguments. |
| `strict: true` | Guarantees Claude's arguments match the schema exactly. |
| `stop_reason: "tool_use"` | Claude wants one or more tools run before it can continue. |
| `tool_use` block | One request: `id`, `name` and `input`. |
| `tool_result` block | Your answer to one request, sent in a **user** message with the matching `tool_use_id`. |
| `is_error: true` | Marks a `tool_result` as a failure, so Claude can retry or work around it. |
| Agent loop | `while stop_reason == "tool_use"`: run the tools, send the results, call again. |
| Tool runner (beta) | An SDK helper that runs the agent loop for you. |

## The loop in one picture

![The agent loop: Claude is called with the messages and tools; if stop_reason is tool_use, your code runs the tools and appends the tool results, then calls Claude again; on end_turn the final answer is returned.](diagrams/agent-loop.svg)

## Setup

Set up credentials and, optionally, `CLAUDE_MODEL` and `CLAUDE_EFFORT` (see the root [README](../../README.md)).

```bash
cd python && uv sync          # Python
cd typescript && npm install  # TypeScript
```

## Steps

| Step | What you learn | Python | TypeScript |
|------|----------------|--------|------------|
| 1 | Do one tool call by hand: `tool_use` → run it → `tool_result` → answer | `uv run 01_tool_call_anatomy.py` | `npm run step1` |
| 2 | The agent loop, driven by `stop_reason`, with a `MAX_TURNS` guard | `uv run 02_agent_loop.py` | `npm run step2` |
| 3 | Two tools, parallel calls, and a failing tool (`is_error`) | `uv run 03_parallel_tools_and_errors.py` | `npm run step3` |
| 4 | The SDK tool runner (beta) runs the same loop for you | `uv run 04_tool_runner.py` | `npm run step4` |
| 5 | A server tool (web search) as a fallback for cities your tools don't know | `uv run 05_web_search_fallback.py` | `npm run step5` |

Read each file's header comment before you run it: it lists what to watch for.

### Where things live

| What | Where | Shared by both languages? |
|------|-------|---------------------------|
| System prompts and questions | [`prompts/Exc_01.md` … `Exc_05.md`](prompts/) | Yes |
| Tool definitions (what Claude sees) | [`prompts/tools.json`](prompts/tools.json) | Yes |
| Fake weather data | [`data/weather.json`](data/weather.json) | Yes |
| Tool implementations (what your code runs) | `python/tools.py`, `typescript/src/tools.ts` | No, one per language |

The tools are hardcoded lookups: `get_weather("Austin")` always returns
`Weather in Austin: 95F, sunny, humidity 40%`. In a real app, `run_tool` would call a weather
API, a database, or anything else. The loop wouldn't change.

## Exercises

1. **Step 1:** Change the question in `Exc_01.md` to "What is 2 + 2?". Does Claude still call
   the tool? What does `stop_reason` say?
2. **Step 1:** Comment out the line that appends the assistant turn before the tool results.
   What error does the API return, and why does the `tool_use_id` need a matching `tool_use`?
3. **Step 2:** Make `get_weather` raise an error for Austin. How does Claude respond to the
   `is_error` result?
4. **Step 2:** Set `MAX_TURNS = 1`. What happens, and why is this guard important in
   production?
5. **Step 3:** Count the tool calls per turn. Did Claude request the lookups in parallel? Edit
   the system prompt in `Exc_03.md` so it doesn't mention parallel lookups, and compare.
6. **Step 3:** Add `"denver"` to `data/weather.json` and run again. Then add a new tool
   (for example `get_uv_index`) to `tools.json` and implement it in both `tools` files.
7. **Step 3:** Rewrite the `get_forecast` description so it no longer says "after today".
   Does Claude still pick the right tool for each city?
8. **Step 2 (human in the loop):** Before running each tool, ask the user `Run get_weather?
   [y/n]`. If they say no, return an `is_error` result saying "user declined". Why is this
   easier in your own loop than in the tool runner?
9. **Step 5:** Run step 4 and step 5 and compare the Denver part of the answers. Then remove the
   line "only after they return that error" from `Exc_05.md`. Does the order check still pass?
10. **Step 5:** Add `"denver"` to `data/weather.json`. Does Claude still search the web? Try
    `"allowed_domains": ["weather.gov"]` on the web search tool and see how the sources change.

Step 5 uses the web search server tool. An admin must enable it in the Claude Console, and each
search is billed on top of tokens (`max_uses` limits it to 3 per request).

## Further reading

- [Tool use overview](https://platform.claude.com/docs/en/agents-and-tools/tool-use/overview)
- [Implementing tool use](https://platform.claude.com/docs/en/agents-and-tools/tool-use/implement-tool-use)
- [Tool runner (SDK)](https://platform.claude.com/docs/en/agents-and-tools/tool-use/tool-runner)
- [Parallel tool use](https://platform.claude.com/docs/en/agents-and-tools/tool-use/parallel-tool-use)
- [Web search tool](https://platform.claude.com/docs/en/agents-and-tools/tool-use/web-search-tool)
- [Strict tool use](https://platform.claude.com/docs/en/agents-and-tools/tool-use/strict-tool-use)
