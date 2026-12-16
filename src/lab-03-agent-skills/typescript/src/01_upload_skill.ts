/**
 * Step 1: upload the skill to your workspace with the Skills API.
 *
 * Run:  npm run step1
 *
 * What to notice:
 * - A skill is just a folder with a SKILL.md at its root, plus any other files it needs: here a
 *   policy, a report template and a Python script (see ../skills/weekly-ticket-report/).
 * - SKILL.md starts with frontmatter. Its `name` and `description` are what Claude sees up
 *   front; everything else is read only when Claude decides the skill is relevant.
 * - The first upload creates the skill. Running this again uploads a new *version* of the same
 *   skill, so edit the skill's files and re-run to update it.
 * - Uploaded skills are private to your workspace. Step 4 deletes it again.
 */
import Anthropic from "@anthropic-ai/sdk";
import { loadEnv } from "./env.js";
import { findSkill, skillFiles, skillName, skillUploads } from "./skillHelpers.js";

loadEnv(); // loads the repo-root .env if present (optional)

const client = new Anthropic();
const name = skillName();
console.log(`Skill: ${name}`);
for (const [path, content] of skillFiles()) console.log(`  ${path}  (${content.length} bytes)`);

const existing = await findSkill(client);
if (existing === undefined) {
  const skill = await client.skills.create({ files: await skillUploads(), display_name: name });
  console.log(`\nCreated skill ${skill.id} (version ${skill.latest_version_id}).`);
} else {
  const version = await client.skills.versions.create(existing.id, { files: await skillUploads() });
  console.log(`\nThe skill already existed (${existing.id}). Uploaded a new version: ${version.id}.`);
}
console.log("Next: run step 2 (no skill), then step 3 (with the skill), and compare the reports.");
