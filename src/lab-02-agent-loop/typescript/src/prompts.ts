import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";

/**
 * Loads prompt text from the lab's shared `prompts/` folder (also used by the Python code).
 * There is one Markdown file per exercise (for example `prompts/Exc_02.md`), and each prompt
 * sits under its own `## Section` heading. An exercise can also set its model and effort in
 * optional `## Model` and `## Effort` sections (see `loadModel` and `loadEffort`).
 */
const PROMPTS_DIR = fileURLToPath(new URL("../../prompts/", import.meta.url));
const SECTION_HEADING = /^##\s+(.+?)\s*$/;

/** Return every section of prompts/<exercise>.md as { section name: text }. */
export function loadPrompts(exercise: string): Record<string, string> {
  const text = readFileSync(`${PROMPTS_DIR}${exercise}.md`, "utf8").replace(/<!--[\s\S]*?-->/g, "");

  const sections: Record<string, string> = {};
  let name: string | undefined;
  let body: string[] = [];
  for (const line of text.split(/\r?\n/)) {
    const heading = SECTION_HEADING.exec(line);
    if (heading) {
      if (name !== undefined) sections[name] = body.join("\n").trim();
      name = heading[1];
      body = [];
    } else if (name !== undefined) {
      body.push(line);
    }
  }
  if (name !== undefined) sections[name] = body.join("\n").trim();
  return sections;
}

/** Return the text under `## <section>` in prompts/<exercise>.md (case-insensitive). */
export function loadPrompt(exercise: string, section: string): string {
  const sections = loadPrompts(exercise);
  const match = Object.keys(sections).find((n) => n.toLowerCase() === section.toLowerCase());
  if (match === undefined) {
    const found = Object.keys(sections).join(", ") || "none";
    throw new Error(`No "## ${section}" section in prompts/${exercise}.md. Found: ${found}`);
  }
  return sections[match];
}

/** Return the text under `## <section>`, or "" if the exercise has no such section. */
function optionalSection(exercise: string, section: string): string {
  const sections = loadPrompts(exercise);
  const match = Object.keys(sections).find((n) => n.toLowerCase() === section.toLowerCase());
  return match === undefined ? "" : sections[match];
}

export const DEFAULT_MODEL = "claude-opus-5-5";

/**
 * Return the model id for an exercise, for `model: ...`.
 * Order: the exercise's `## Model` section in prompts/<exercise>.md, then CLAUDE_MODEL
 * (from .env or the shell), then "claude-opus-5-5". The id is used as written.
 */
export function loadModel(exercise: string): string {
  const value = (optionalSection(exercise, "Model") || process.env.CLAUDE_MODEL || DEFAULT_MODEL).trim();
  if (!value || /\s/.test(value)) {
    throw new Error(`Model "${value}" is not valid: put only the model id, such as claude-opus-5-5`);
  }
  return value;
}

export const EFFORT_LEVELS = ["low", "medium", "high", "xhigh", "max"] as const;
export type Effort = (typeof EFFORT_LEVELS)[number];
export const DEFAULT_EFFORT: Effort = "medium";

/**
 * Return the effort for an exercise, for `output_config: { effort }`.
 * Order: the exercise's `## Effort` section in prompts/<exercise>.md, then CLAUDE_EFFORT
 * (from .env or the shell), then "medium".
 */
export function loadEffort(exercise: string): Effort {
  const value = (optionalSection(exercise, "Effort") || process.env.CLAUDE_EFFORT || DEFAULT_EFFORT).trim().toLowerCase();
  if (!(EFFORT_LEVELS as readonly string[]).includes(value)) {
    throw new Error(`Effort "${value}" is not valid. Use one of: ${EFFORT_LEVELS.join(", ")}`);
  }
  return value as Effort;
}
