/**
 * Step 2: the baseline. Claude writes the report with the ticket tool only, and no skill.
 *
 * Run:  npm run step2
 *
 * What to notice:
 * - This is the agent loop from Lab 02: Claude calls get_recent_tickets, your code runs it, and
 *   Claude writes a report from the result.
 * - Claude has the data, but not your team's know-how: it doesn't know your SLA targets, your
 *   escalation rules or your report format. So it guesses, and the report changes from run to
 *   run. Run it twice and compare.
 * - Keep this output. Step 3 asks the same question with the same prompts, plus the skill.
 */
import Anthropic from "@anthropic-ai/sdk";
import { loadEnv } from "./env.js";
import { loadEffort, loadModel, loadPrompt } from "./prompts.js";
import { loadTools, runTool } from "./tools.js";

loadEnv(); // loads the repo-root .env if present (optional)
const MODEL = loadModel("Exc_02"); // "## Model" in prompts/Exc_02.md, else CLAUDE_MODEL in .env
const EFFORT = loadEffort("Exc_02"); // "## Effort" in prompts/Exc_02.md, else CLAUDE_EFFORT in .env
const SYSTEM_PROMPT = loadPrompt("Exc_02", "System Prompt");
const QUESTION = loadPrompt("Exc_02", "Question");
const TOOLS = loadTools();
const MAX_TURNS = 10;

const client = new Anthropic();
console.log(`USER: ${QUESTION}\n`);
const messages: Anthropic.MessageParam[] = [{ role: "user", content: QUESTION }];
let inputTokens = 0;
let outputTokens = 0;
let final: Anthropic.Message | undefined;

for (let turn = 1; turn <= MAX_TURNS; turn++) {
  const response = await client.messages.create({
    model: MODEL,
    max_tokens: 16000,
    output_config: { effort: EFFORT },
    thinking: { type: "adaptive", display: "summarized" },
    system: SYSTEM_PROMPT,
    tools: TOOLS,
    messages,
  });
  inputTokens += response.usage.input_tokens;
  outputTokens += response.usage.output_tokens;
  console.log(`[turn ${turn}] stop_reason = ${response.stop_reason}`);
  messages.push({ role: "assistant", content: response.content });

  if (response.stop_reason !== "tool_use") {
    final = response;
    break;
  }

  const results: Anthropic.ToolResultBlockParam[] = [];
  for (const block of response.content) {
    if (block.type === "thinking" && block.thinking) {
      console.log(`  Thinking: ${block.thinking}`);
    } else if (block.type === "tool_use") {
      console.log(`  -> ${block.name}(${JSON.stringify(block.input)})`);
      try {
        const output = runTool(block.name, block.input);
        results.push({ type: "tool_result", tool_use_id: block.id, content: output });
        console.log(`  <- ${JSON.parse(output).count} tickets`);
      } catch (err) {
        // report the failure to Claude instead of crashing
        const message = `Error: ${(err as Error).message}`;
        results.push({ type: "tool_result", tool_use_id: block.id, content: message, is_error: true });
        console.log(`  <- ${message}`);
      }
    }
  }
  messages.push({ role: "user", content: results });
}

if (final) {
  const text = final.content
    .filter((b): b is Anthropic.TextBlock => b.type === "text")
    .map((b) => b.text)
    .join("");
  console.log(`\nCLAUDE:\n${text}`);
  console.log(`\nTokens: ${inputTokens} in, ${outputTokens} out`);
} else {
  console.log(`[stopped: no final answer after ${MAX_TURNS} turns]`);
}
