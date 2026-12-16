/**
 * Step 1: your first request to the Claude Messages API.
 *
 * Run:  npm run step1
 *
 * What to notice:
 * - One endpoint, POST /v1/messages, takes a model, max_tokens and a list of messages.
 * - The response's `content` is a list of typed blocks. Narrow by `.type` before reading `.text`.
 * - `stop_reason` tells you why Claude stopped, and `usage` tells you what you were billed for.
 */
import Anthropic from "@anthropic-ai/sdk";
import { loadEnv } from "./env.js";
import { loadEffort, loadModel, loadPrompt } from "./prompts.js";

loadEnv(); // loads the repo-root .env if present (optional)
const MODEL = loadModel("Exc_01"); // "## Model" in prompts/Exc_01.md, else CLAUDE_MODEL in .env
const EFFORT = loadEffort("Exc_01"); // "## Effort" in prompts/Exc_01.md, else CLAUDE_EFFORT in .env
const QUESTION = loadPrompt("Exc_01", "Question");

const client = new Anthropic(); // credentials: ANTHROPIC_API_KEY or `ant auth login`

const response = await client.messages.create({
  model: MODEL,
  max_tokens: 16000,
  output_config: { effort: EFFORT },
  messages: [{ role: "user", content: QUESTION }],
});

// response.content can hold several block types (text, thinking, tool_use, ...).
for (const block of response.content) {
  if (block.type === "text") {
    console.log(block.text);
  }
}

console.log("\n--- response metadata ---");
console.log(`id:            ${response.id}`);
console.log(`model:         ${response.model}`);
console.log(`stop_reason:   ${response.stop_reason}`);
console.log(`input tokens:  ${response.usage.input_tokens}`);
console.log(`output tokens: ${response.usage.output_tokens}`);
console.log(`block types:   ${response.content.map((b) => b.type).join(", ")}`);
