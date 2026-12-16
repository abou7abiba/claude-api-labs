# Lab 04 prompts and tools

Shared by the Python and TypeScript code. Edit these files to change what Claude is told, or
which tools it sees, with no code change.

| File | Step | Contents |
| --- | --- | --- |
| `Exc_01.md` | 1 | `System Prompt`, `Question` |
| `Exc_02.md` | 2 | `System Prompt` (adds "load only what you need"), `Question` (the same as step 1 on purpose) |
| `Exc_03.md` | 3 | `System Prompt`, `Question` with a `{ticket}` placeholder, filled with each ticket's summary |
| `Exc_04.md` | 4 | `System Prompt` (the one-line triage format), `Triage Request` with a `{ticket_id}` placeholder, `Final Question` |
| `Exc_05.md` | 5 | `System Prompt`, `Session 1`, `Session 2` |
| `tools.json` | 2, 4, 5 | Tool definitions sent to Claude (see below) |

Every `Exc` file also has `## Model` (`claude-haiku-5-5`) and `## Effort` (`low`), so the lab
is cheap to run while you learn. Delete both sections to use your `.env` defaults instead.

Steps 1 and 2 ask the same question, so any difference in tokens or answer comes from how
the context is loaded. The data the tools return is in [`../data/`](../data/).

## Tools

`tools.json` holds four strict tools. Each step sends the ones it needs:

| Tool | Returns | Used in |
| --- | --- | --- |
| `get_recent_tickets(days)` | Ticket summaries from the last N days (the Lab 03 tool) | 2, 5 |
| `get_ticket_thread(ticket_id)` | The full thread of one ticket, logs included (thousands of tokens) | 2, 4, 5 |
| `search_help_center(query)` | The top 3 matching article ids and titles | 2, 5 |
| `get_help_article(article_id)` | One help article | 2, 5 |

Step 5 also gives Claude the memory tool (`memory_20250818`). It is defined by the API, not
in `tools.json`.

## Prompt file format

Each `## Heading` starts a section that runs until the next `## `. Code loads one section with
`load_prompt("Exc_04", "Final Question")` in Python or `loadPrompt("Exc_04", "Final Question")`
in TypeScript. Section names are case-insensitive. HTML comments are removed, and text before
the first `##` is ignored. Use `###` or deeper for headings inside a prompt.

Optional sections:

- `## Model` (a model id such as `claude-haiku-5-5`) sets the model for that exercise.
  Without it, the labs use `CLAUDE_MODEL` from `.env`, then `claude-opus-5-5`.
- `## Effort` (`low`, `medium`, `high`, `xhigh` or `max`) sets the effort for that exercise.
  Without it, the labs use `CLAUDE_EFFORT` from `.env`, then `medium`.
- `## Compaction Instructions` in `Exc_04.md` replaces the API's default summarization prompt
  when compaction fires. It replaces it entirely, so say everything the summary must keep.
