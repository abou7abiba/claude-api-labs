/**
 * Helpers for the lab's skill: where its files are, its name, and finding it in your workspace.
 * The skill itself lives in ../skills/weekly-ticket-report/ and is shared with Python.
 */
import Anthropic, { toFile } from "@anthropic-ai/sdk";
import { readdirSync, readFileSync } from "node:fs";
import { join, relative } from "node:path";
import { fileURLToPath } from "node:url";

export const SKILL_DIR = fileURLToPath(new URL("../../skills/weekly-ticket-report", import.meta.url));

/** The `name` from SKILL.md's frontmatter. It is also the skill's display name. */
export function skillName(): string {
  const frontmatter = readFileSync(join(SKILL_DIR, "SKILL.md"), "utf8").split("---")[1] ?? "";
  const match = /^name:\s*(.+?)\s*$/m.exec(frontmatter);
  if (!match) throw new Error(`No name: in the frontmatter of ${join(SKILL_DIR, "SKILL.md")}`);
  return match[1];
}

/** Every file of the skill as [path, content]. Paths start with the skill's folder name, for
 * example "weekly-ticket-report/SKILL.md", because the API needs one top-level folder. */
export function skillFiles(): [string, Buffer][] {
  const parent = join(SKILL_DIR, "..");
  return readdirSync(SKILL_DIR, { recursive: true, withFileTypes: true })
    .filter((entry) => entry.isFile() && !entry.parentPath.includes("__pycache__"))
    .map((entry): [string, Buffer] => {
      const full = join(entry.parentPath, entry.name);
      return [relative(parent, full).split("\\").join("/"), readFileSync(full)];
    })
    .sort(([a], [b]) => a.localeCompare(b));
}

/** The files, ready to upload with client.skills.create / client.skills.versions.create. */
export async function skillUploads() {
  return Promise.all(skillFiles().map(([path, content]) => toFile(content, path)));
}

/** The uploaded skill with this name in your workspace, or undefined if step 1 hasn't run. */
export async function findSkill(client: Anthropic): Promise<Anthropic.Skill | undefined> {
  const name = skillName();
  for await (const skill of client.skills.list({ source: "custom" })) {
    if (skill.display_name === name) return skill;
  }
  return undefined;
}
