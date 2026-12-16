# Claude API Labs

Hands-on labs for learning the [Claude API](https://platform.claude.com/docs). Each lab sits in
its own folder under [`src/`](src/) and is a self-contained project: it has its own
dependencies and README, and you run it from inside its folder. A lab can ship in more than one
language, mostly **Python** and **TypeScript**, with each language in its own subfolder.

## Repository layout

![How a lab is organised: shared prompts, tool definitions and data feed both the Python and TypeScript projects, which call the Claude API.](docs/diagrams/lab-anatomy.svg)

<details>
<summary>Folder tree</summary>

```
claude-api-labs/
├── README.md                  ← you are here
├── .env.example               ← copy to .env (optional; see "Credentials")
├── .gitignore
├── .editorconfig
├── docs/
│   ├── adding-a-lab.md        ← conventions + checklist for new labs
│   └── diagrams/              ← repo-level SVG diagrams
├── tools/diagrams/            ← build.py + svgkit.py: regenerate every SVG diagram
├── templates/                 ← copy these to start a new lab
│   ├── prompts/
│   ├── python/
│   └── typescript/
└── src/
    └── lab-01-first-api-call/
        ├── README.md          ← objectives, concepts, steps, exercises
        ├── prompts/           ← system prompts and questions (.md), shared by all languages
        ├── python/            ← uv project: pyproject.toml + numbered scripts
        └── typescript/        ← npm project: package.json + src/*.ts
```

</details>

Naming convention: `src/lab-NN-short-kebab-name/{python,typescript}/`. All prompt text
(system prompts, user questions) lives in the lab's `prompts/` folder as Markdown, so you can edit
prompts without touching code, and every language sends exactly the same text.

## Labs

| #  | Lab | Topics | Languages |
|----|-----|--------|-----------|
| 01 | [First API call](src/lab-01-first-api-call/) | Messages API, system prompts, effort and thinking, multi-turn, streaming, errors and refusals | Python, TypeScript |
| 02 | [The agent loop](src/lab-02-agent-loop/) | Tool definitions, tool_use / tool_result, the agent loop, parallel calls, tool errors, tool runner | Python, TypeScript |
| 03 | [Agent Skills for a support desk](src/lab-03-agent-skills/) | Writing a skill, the Skills API, `container.skills` + code execution, progressive disclosure, tool vs skill | Python, TypeScript |
| 04 | [Context management](src/lab-04-context-management/) | Just-in-time context, prompt caching, server-side compaction, the memory tool | Python, TypeScript |

## Prerequisites

| Tool | Version | Used for |
|------|---------|----------|
| [uv](https://docs.astral.sh/uv/) | 0.5+ | Python labs (installs Python 3.12+ for you) |
| [Node.js](https://nodejs.org/) | 20+ | TypeScript labs |
| [`ant` CLI](https://platform.claude.com/docs) *(recommended)* | latest | Sign in to the Claude Console without an API key |

## Credentials

The SDK clients in these labs take no arguments (`Anthropic()` / `new Anthropic()`). They find
credentials on their own, in this order:

1. **Browser sign-in (recommended):** run `ant auth login` once and sign in with your
   [Claude Console](https://platform.claude.com) account. You don't need to create or paste an
   API key.
2. **API key:** create one in the Console, then either export `ANTHROPIC_API_KEY` in your shell
   or copy `.env.example` to `.env` at the repo root and fill it in. Every lab loads the root
   `.env` automatically.

> If you also use Claude Code and it warns that its own `/login` is expiring, run `/login`
> before continuing. Otherwise Claude Code may switch to the `ant` sign-in.

## Choosing the model

Every request's model comes from, in order:

1. A `## Model` section in the exercise's `prompts/Exc_NN.md`, for example:

   ```markdown
   ## Model

   claude-haiku-5-5
   ```

2. `CLAUDE_MODEL` in your shell or the root `.env`, for example `CLAUDE_MODEL=claude-sonnet-5-5`.
3. `claude-opus-5-5`, if neither is set.

The model id is used as written. A variable exported in your shell takes precedence over
`.env`, so you can try another model for one run, for example
`CLAUDE_MODEL=claude-sonnet-5-5 uv run 01_hello_claude.py`. That works only for exercises with
no `## Model` section; to override one that has it, edit or delete the section.

Lab 04's exercises set `claude-haiku-5-5` with effort `low`, because they send a lot of tokens
on purpose. Delete those two sections to run Lab 04 on your default model.

Some features depend on the model: for example, effort levels, thinking settings and the
minimum length for prompt caching differ between models.

## Choosing the effort

Every request sends `output_config={"effort": ...}`, which trades answer depth against tokens
and time (`low`, `medium`, `high`, `xhigh`, `max`). The value comes from, in order:

1. An `## Effort` section in the exercise's `prompts/Exc_NN.md`, for example:

   ```markdown
   ## Effort

   high
   ```

2. `CLAUDE_EFFORT` in your shell or the root `.env`.
3. `medium`, if neither is set.

Lab 01 step 2 is the exception: it compares `low` and `high` on purpose, so it sets them itself.

`.env` is git-ignored. Never commit keys.

## Running a lab

```bash
# Python
cd src/lab-01-first-api-call/python
uv sync
uv run 01_hello_claude.py

# TypeScript
cd src/lab-01-first-api-call/typescript
npm install
npm run step1
```

Each lab's README lists every step and command.

> **Cost note:** the labs make real, billed API calls. The default model is
> `claude-opus-5-5` ($4 / $20 per million input / output tokens). See "Choosing the model" to
> switch to another one. One lab run costs a few cents at most.
