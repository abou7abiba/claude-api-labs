# CLAUDE.md

Hands-on labs for learning the Claude API, one self-contained lab per folder under `src/`
(Python and TypeScript). The owner is working through a course and builds the labs with Claude.

## Read these first

- [README.md](README.md): layout, credentials, how model and effort are chosen, how to run a lab.
- [docs/adding-a-lab.md](docs/adding-a-lab.md): the checklist and code conventions for a new
  lab. **Follow it exactly**; it is the source of truth. In short: copy `templates/`, prompt text
  only in `prompts/Exc_NN.md`, `load_model` / `load_effort` / `load_prompt`, no-argument
  clients, numbered self-contained step files, a README with *Objectives, Key concepts, Setup,
  Steps, Exercises, Further reading*, a row in the root README's Labs table.
- Labs 01-04 are finished. Use them (Lab 04 especially) as the reference for structure, tone
  and level of detail.

## How a new lab is made (the Lab 05 approach)

The owner supplies **example material** for the topic (a notebook, a script, course notes).
That material is input, not a template: it usually breaks the repo conventions.

1. **Read the example and explain the topic** back to the owner: the concepts it teaches and
   how they map onto the Claude API today.
2. **Propose the lab before building it**: the steps (`01_*`, `02_*`, ...), the exercises, the
   data files, the model and effort for each exercise, and the expected cost of one full run.
   List every assumption and get it confirmed (AskUserQuestion, recommended option first).
3. **Build it the repo's way**: move prompt text into `prompts/Exc_NN.md`, replace hardcoded
   models with `## Model` sections, Python in `python/` (uv project), TypeScript in
   `typescript/` if the lab ships both, diagrams as SVG, README, root Labs table row.
4. **Verify**: `uv sync` and run each step (cheaply), `npm install` + `npm run stepN` for
   TypeScript, then report the real cost.

## Lab 05 status: under development

`src/lab-05-prompt-evaluation/` (topic: **prompt evaluation**) is **not a finished lab**.
What is there is **source material for building it**, not a pattern to copy:

- `python/001_prompt_evals.ipynb`: the example notebook the owner received and is still
  completing (client setup, a `chat()` helper, a start on `generate_dataset()` for an eval
  dataset). Treat its content as the topic outline and its code as the behaviour to reproduce.
- `python/pyproject.toml`, `uv.lock`, `.python-version` (3.13): a working environment, with
  `ipykernel` as a dev dependency so the notebook runs in VS Code (select the
  `lab-05-prompt-evaluation` `.venv` as the kernel).

Not done yet: `README.md`, `prompts/`, numbered step files, TypeScript, diagrams, the Labs table
row. **Wait until the owner says the notebook is ready**, then follow "How a new lab is made".
The notebook departs from the conventions in ways the finished lab must not: hardcoded
`claude-haiku-4-5`, prompt text in code, the `001_` file name, and a `temperature` argument
(accepted by `chat()` but no longer sent; see below).

## Working rules

- **Confirm assumptions before implementing.** Investigate first, then ask; do not guess scope,
  precedence or side effects (pricing, docs, other labs).
- **Keep runs cheap.** The owner learns on a limited API credit (about $100). Token-heavy steps
  get `## Model` `claude-haiku-5-5` and `## Effort` `low` in their prompt file (as in Lab 04),
  and each lab README states what a run costs. Ask before running anything billed beyond a
  tiny smoke test.
- **Diagrams are SVG, never ASCII art.** Add a builder to `tools/diagrams/build.py`, run
  `uv run --no-project python tools/diagrams/build.py`, embed with `![alt](diagrams/name.svg)`.
- **Never commit secrets.** `.env` (repo root) holds the API key and is git-ignored; only
  `.env.example` is tracked. The repo is public.
- Python environments are per lab: `cd src/lab-NN-.../python && uv sync`. Never `pip install`
  into the global uv Python (it is externally managed and refuses).

## Claude API pitfalls seen in this repo

- The `anthropic` Python SDK 2.x sends API version `2026-10-21`: `temperature`, `top_p` and
  `top_k` are rejected (400) on every model, even at default values. There is no replacement.
- Check current model ids, parameters and pricing with the `claude-api` skill rather than from
  memory; the API changes often.
