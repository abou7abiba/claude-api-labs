# Lab 02 prompts and tools

Shared by the Python and TypeScript code. Edit these files to change what Claude is told, or
which tools it sees, with no code change.

| File | Step | Contents |
|------|------|----------|
| `Exc_01.md` | 1 | `Question` |
| `Exc_02.md` | 2 | `System Prompt`, `Question` |
| `Exc_03.md` | 3 | `System Prompt`, `Question` |
| `Exc_04.md` | 4 | `System Prompt`, `Question` |
| `Exc_05.md` | 5 | `System Prompt`, `Question` |
| `tools.json` | all | Tool definitions sent to Claude: `get_weather` and `get_forecast` |

The fake weather data that the tools return is in [`../data/weather.json`](../data/weather.json).

## Prompt file format

Each `## Heading` starts a section that runs until the next `## `. Code loads one section with
`load_prompt("Exc_02", "System Prompt")` in Python or `loadPrompt("Exc_02", "System Prompt")` in
TypeScript. Section names are case-insensitive. HTML comments are removed, and text before the
first `##` is ignored. Use `###` or deeper for headings inside a prompt.

- An optional `## Model` section (a model id such as `claude-haiku-5-5`) sets the model for
  that exercise. Without it, the labs use `CLAUDE_MODEL` from `.env`, then `claude-opus-5-5`.
- An optional `## Effort` section (`low`, `medium`, `high`, `xhigh` or `max`) sets the effort
  for that exercise. Without it, the labs use `CLAUDE_EFFORT` from `.env`, then `medium`.

## Tool definitions

Each tool in `tools.json` has:

- `name`: what Claude calls it, and what the code dispatches on.
- `description`: when and why to use it. Claude relies on this to pick a tool, so write it
  like a prompt.
- `input_schema`: a JSON Schema for the arguments.
- `strict: true`: guarantees that the arguments Claude sends match the schema. Strict schemas
  must set `"additionalProperties": false` and list every property in `required`.

If you add a tool here, also add its implementation in `python/tools.py` and
`typescript/src/tools.ts`.
