/**
 * Step 1: the anatomy of a tool call, done by hand.
 *
 * Run:  npm run step1
 *
 * What to notice:
 * - `tools` tells Claude what it *can* do: a name, a description and a JSON schema for each tool.
 * - Claude does not run the tool. It answers with stop_reason "tool_use" and a `tool_use` block
 *   that says which tool to call, with which input, plus an `id`.
 * - Your code runs the tool, then sends the output back as a `tool_result` block (in a user
 *   message) with the same `tool_use_id`. Claude reads the result and writes the final answer.
 * - That is two API calls for one question: act, look at the result, then answer.
 */
import Anthropic from "@anthropic-ai/sdk";
import { loadEnv } from "./env.js";
import { loadEffort, loadModel, loadPrompt } from "./prompts.js";
import { loadTools, runTool } from "./tools.js";

loadEnv(); // loads the repo-root .env if present (optional)
const MODEL = loadModel("Exc_01"); // "## Model" in prompts/Exc_01.md, else CLAUDE_MODEL in .env
const EFFORT = loadEffort("Exc_01"); // "## Effort" in prompts/Exc_01.md, else CLAUDE_EFFORT in .env
const QUESTION = loadPrompt("Exc_01", "Question");
const TOOLS = loadTools("get_weather");

const textOf = (message: Anthropic.Message) =>
  message.content
    .filter((b): b is Anthropic.TextBlock => b.type === "text")
    .map((b) => b.text)
    .join("");

const client = new Anthropic();
const messages: Anthropic.MessageParam[] = [{ role: "user", content: QUESTION }];

// --- Call 1: Claude decides it needs a tool --------------------------------------------------
console.log(`USER: ${QUESTION}\n`);
const first = await client.messages.create({ model: MODEL, max_tokens: 16000, output_config: { effort: EFFORT }, tools: TOOLS, messages });
console.log(`[call 1] stop_reason = ${first.stop_reason}`);
console.log(`[call 1] block types = ${first.content.map((b) => b.type).join(", ")}`);

const toolUses = first.content.filter((b): b is Anthropic.ToolUseBlock => b.type === "tool_use");
if (toolUses.length === 0) {
  console.log(`\nClaude answered without a tool:\n${textOf(first)}`);
  process.exit(0);
}

// --- Your code acts: run each requested tool ---------------------------------------------------
const results: Anthropic.ToolResultBlockParam[] = [];
for (const toolUse of toolUses) {
  console.log(`\n[tool_use] id    = ${toolUse.id}`);
  console.log(`[tool_use] name  = ${toolUse.name}`);
  console.log(`[tool_use] input = ${JSON.stringify(toolUse.input)}`);
  const output = runTool(toolUse.name, toolUse.input);
  console.log(`[tool_result]      ${output}`);
  results.push({ type: "tool_result", tool_use_id: toolUse.id, content: output });
}

// --- Call 2: send the results back; Claude writes the answer ------------------------------------
messages.push({ role: "assistant", content: first.content }); // Claude's turn, unchanged
messages.push({ role: "user", content: results }); // tool results go in a *user* turn

const second = await client.messages.create({ model: MODEL, max_tokens: 16000, output_config: { effort: EFFORT }, tools: TOOLS, messages });
console.log(`\n[call 2] stop_reason = ${second.stop_reason}\n`);
console.log(`CLAUDE: ${textOf(second)}`);
