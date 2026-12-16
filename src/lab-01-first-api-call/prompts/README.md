# Lab 01 prompts

The prompt text for this lab, shared by the Python and TypeScript code. There is one file per
exercise (step), with one `## Section` per prompt. Edit a file here to change what Claude is
told, with no code change. Both languages pick it up on the next run.

| File | Step | Sections |
|------|------|----------|
| `Exc_01.md` | 1 | `Question` |
| `Exc_02.md` | 2 | `Question`, `System Prompt` |
| `Exc_03.md` | 3 | `System Prompt`, `Effort` |
| `Exc_04.md` | 4 | `Question` |
| `Exc_05.md` | 5 | `Truncation Question`, `Error Question`, `Fallback Question`, `Effort` |

## File format

```markdown
## Question

Why would I use an API instead of the chat app?

## System Prompt

You are a patient programming tutor for beginners.
```

- Each `## Heading` starts a section. Its text runs until the next `## ` heading.
- Code loads one section: `load_prompt("Exc_02", "System Prompt")` in Python,
  `loadPrompt("Exc_02", "System Prompt")` in TypeScript. Section names are case-insensitive.
- Leading and trailing whitespace is trimmed. HTML comments (`<!-- ... -->`) are removed, so
  use them for notes to students.
- To use headings inside a prompt, use `###` or deeper. Only `##` starts a new section.
- Text before the first `##` heading (for example a `# Title`) is ignored.
- An optional `## Model` section (a model id such as `claude-haiku-5-5`) sets the model for
  that exercise. Without it, the labs use `CLAUDE_MODEL` from `.env`, then `claude-opus-5-5`.
- An optional `## Effort` section (`low`, `medium`, `high`, `xhigh` or `max`) sets the effort
  for that exercise. Without it, the labs use `CLAUDE_EFFORT` from `.env`, then `medium`.
