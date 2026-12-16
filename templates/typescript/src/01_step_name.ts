/**
 * Step 1: <what this step teaches>.
 *
 * Run:  npm run step1
 *
 * What to notice:
 * - <key point 1>
 * - <key point 2>
 */
import Anthropic from "@anthropic-ai/sdk";
import { loadEnv } from "./env.js";
import { loadEffort, loadPrompt } from "./prompts.js";

loadEnv(); // loads the repo-root .env if present (optional)
const MODEL = process.env.CLAUDE_MODEL || "claude-opus-5-5"; // set CLAUDE_MODEL in .env to switch models
const EFFORT = loadEffort("Exc_01"); // "## Effort" in prompts/Exc_01.md, else CLAUDE_EFFORT in .env
const SYSTEM_PROMPT = loadPrompt("Exc_01", "System Prompt");
const QUESTION = loadPrompt("Exc_01", "Question");

const client = new Anthropic();

const response = await client.messages.create({
  model: MODEL,
  max_tokens: 16000,
  output_config: { effort: EFFORT },
  system: SYSTEM_PROMPT,
  messages: [{ role: "user", content: QUESTION }],
});
for (const block of response.content) {
  if (block.type === "text") console.log(block.text);
}
