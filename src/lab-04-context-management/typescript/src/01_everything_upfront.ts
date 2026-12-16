/**
 * Step 1: the baseline. Load everything up front, in the system prompt.
 *
 * Run:  npm run step1
 *
 * What to notice:
 * - The system prompt carries the SLA policy, the whole help center, and every ticket of the
 *   week with its full conversation: 70,000 tokens or more. No tools are needed.
 * - The question is about one ticket. Almost everything you sent is irrelevant to it, and you
 *   pay for all of it on every call. Look at the token count and the cost.
 * - More context is not better context: the one fact that matters (all three admins locked out
 *   at once) is buried among 18 threads of pasted logs.
 * - Keep the numbers. Step 2 asks the same question and loads only what it needs.
 */
import Anthropic from "@anthropic-ai/sdk";
import { loadEnv } from "./env.js";
import { loadEffort, loadModel, loadPrompt } from "./prompts.js";
import { everything } from "./tools.js";
import { Usage } from "./usage.js";

loadEnv(); // loads the repo-root .env if present (optional)
const MODEL = loadModel("Exc_01"); // "## Model" in prompts/Exc_01.md, else CLAUDE_MODEL in .env
const EFFORT = loadEffort("Exc_01"); // "## Effort" in prompts/Exc_01.md, else CLAUDE_EFFORT in .env
const SYSTEM_PROMPT = loadPrompt("Exc_01", "System Prompt");
const QUESTION = loadPrompt("Exc_01", "Question");

const client = new Anthropic();
const system = `${SYSTEM_PROMPT}\n\n${everything()}`; // everything, whether it is needed or not
console.log(`System prompt: ${system.length.toLocaleString("en-US")} characters`);
console.log(`USER: ${QUESTION}\n`);

const response = await client.messages.create({
  model: MODEL,
  max_tokens: 16000,
  output_config: { effort: EFFORT },
  system,
  messages: [{ role: "user", content: QUESTION }],
});
const usage = new Usage(MODEL);
usage.add(response.usage);

if (response.stop_reason !== "end_turn") console.log(`[stop_reason = ${response.stop_reason}]`);
const text = response.content
  .filter((b): b is Anthropic.TextBlock => b.type === "text")
  .map((b) => b.text)
  .join("");
console.log(`CLAUDE:\n${text}`);
console.log(`\nEverything up front: ${usage.summary()}`);
