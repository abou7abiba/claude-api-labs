/**
 * Step 4: clean up. Delete the skill and all its versions from your workspace.
 *
 * Run:  npm run step4
 *
 * What to notice:
 * - Versions and the skill are deleted separately. The API won't delete a skill's only remaining
 *   version on its own (400 "cannot delete a Skill's only version"), so this deletes every older
 *   version, then the skill, which removes its last version with it.
 * - Run step 1 again any time to upload it fresh.
 */
import Anthropic from "@anthropic-ai/sdk";
import { loadEnv } from "./env.js";
import { findSkill, skillName } from "./skillHelpers.js";

loadEnv(); // loads the repo-root .env if present (optional)

const client = new Anthropic();
const skill = await findSkill(client);
if (skill === undefined) {
  console.log(`Skill "${skillName()}" not found in your workspace. Nothing to delete.`);
} else {
  const versions: Anthropic.Skills.SkillVersion[] = [];
  for await (const version of client.skills.versions.list(skill.id)) versions.push(version);
  for (const version of versions.slice(1)) {
    // keep one: the API refuses to delete a skill's last version
    await client.skills.versions.delete(version.id, { skill_id: skill.id });
    console.log(`Deleted version ${version.id}`);
  }
  await client.skills.delete(skill.id); // also removes the version that is left
  console.log(`Deleted skill ${skill.display_name} (${skill.id}) and its last version`);
}
