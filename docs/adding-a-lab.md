# Adding a new lab

1. **Pick the next number and a short kebab-case name**, for example `lab-02-tool-use`.
2. **Copy the templates** for the languages the lab will support:
   ```bash
   mkdir src/lab-02-tool-use
   cp -r templates/prompts    src/lab-02-tool-use/prompts
   cp -r templates/python     src/lab-02-tool-use/python
   cp -r templates/typescript src/lab-02-tool-use/typescript
   ```
3. **Rename the project** in `python/pyproject.toml` (`name = "lab-02-tool-use"`) and in
   `typescript/package.json` (`"name": "lab-02-tool-use"`).
4. **Write `src/lab-NN-.../README.md`** with these sections: *Objectives*, *Key concepts*,
   *Setup*, *Steps*, *Exercises*, *Further reading*. Use Lab 01 as the model.
5. **Number the step files** (`01_*.py` / `src/01_*.ts`) so they sort in teaching order. Add
   an npm script for each TypeScript step (`step1`, `step2`, ...).
6. **Add a row to the Labs table** in the root [README](../README.md).

## Code conventions

- Build clients with no arguments (`anthropic.Anthropic()` / `new Anthropic()`) so that
  `ant auth login`, `ANTHROPIC_API_KEY` and the root `.env` all work. Never hardcode keys.
- Set the model at the top of each file, right after loading `.env`:
  `MODEL = load_model("Exc_NN")` (Python) or `const MODEL = loadModel("Exc_NN")` (TypeScript).
  It reads the exercise's optional `## Model` section, then `CLAUDE_MODEL`, then falls back to
  `claude-opus-5-5`. Put a `## Model` section in the prompt file when a step needs a specific
  model (a model-only feature, or a cheaper model for a token-heavy step), and say why in a
  `<!-- -->` comment. Don't hardcode a model in code.
- Never put prompt text in code. Each step (exercise) has one file, `prompts/Exc_NN.md`, with
  one `## Section` per prompt (`## System Prompt`, `## Question`, ...). Load a section with
  `load_prompt("Exc_NN", "System Prompt")` in Python or `loadPrompt("Exc_NN", "System Prompt")`
  in TypeScript. Notes for students go in `<!-- ... -->` comments, which the loader removes.
  List each file and its sections in `prompts/README.md`.
- Pass `output_config={"effort": EFFORT}` on every request, with
  `EFFORT = load_effort("Exc_NN")` (Python) or `const EFFORT = loadEffort("Exc_NN")`
  (TypeScript). It reads the exercise's optional `## Effort` section, then `CLAUDE_EFFORT`, then
  falls back to `medium`. Don't hardcode an effort unless the step is about comparing efforts.
- Use the SDK's own types and helpers (`Anthropic.MessageParam`, `stream.finalMessage()`,
  typed error classes) rather than redefining them.
- Check `response.stop_reason` before trusting `response.content`, and narrow each content
  block by `.type` before reading `.text`.
- Draw diagrams as SVG, never as ASCII art in a code block. Add a builder function to
  `tools/diagrams/build.py` (it uses the on-brand `svgkit.py` from the arch-diagram-svg skill),
  run `uv run --no-project python tools/diagrams/build.py`, and embed the result with
  `![alt text that describes the diagram](diagrams/name.svg)`. Lab diagrams go in
  `src/lab-NN-.../diagrams/`, repo-level ones in `docs/diagrams/`.
- Keep each step file self-contained and runnable on its own. Students read them top to
  bottom.
