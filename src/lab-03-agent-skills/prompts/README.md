# Lab 03 prompts and tools

Shared by the Python and TypeScript code. Edit these files to change what Claude is told, or
which tools it sees, with no code change.

| File | Step | Contents |
|------|------|----------|
| `Exc_02.md` | 2 | `System Prompt`, `Question` |
| `Exc_03.md` | 3 | `System Prompt`, `Question` (the same as step 2 on purpose) |
| `tools.json` | 2, 3 | Tool definition sent to Claude: `get_recent_tickets` |

Steps 1 and 4 only upload and delete the skill, so they have no prompts. The skill's own
instructions are in [`../skills/weekly-ticket-report/`](../skills/weekly-ticket-report/), and
the fake tickets the tool returns are in [`../data/tickets.json`](../data/tickets.json).

## Prompt file format

Each `## Heading` starts a section that runs until the next `## `. Code loads one section with
`load_prompt("Exc_02", "System Prompt")` in Python or `loadPrompt("Exc_02", "System Prompt")` in
TypeScript. Section names are case-insensitive. HTML comments are removed, and text before the
first `##` is ignored. Use `###` or deeper for headings inside a prompt.

- An optional `## Model` section (a model id such as `claude-haiku-5-5`) sets the model for
  that exercise. Without it, the labs use `CLAUDE_MODEL` from `.env`, then `claude-opus-5-5`.
- An optional `## Effort` section (`low`, `medium`, `high`, `xhigh` or `max`) sets the effort
  for that exercise. Without it, the labs use `CLAUDE_EFFORT` from `.env`, then `medium`.

## Prompt or skill?

Everything in the skill could be pasted into the system prompt instead. Use a skill when the
know-how is long, is only needed for some requests, includes scripts or files, or is owned by
someone other than the developer (for example the support lead owns the SLA policy).
