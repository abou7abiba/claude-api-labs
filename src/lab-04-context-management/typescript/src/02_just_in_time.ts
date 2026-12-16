/**
 * Step 2: just-in-time context. Load what the agent needs now; let it pull the rest in.
 *
 * Run:  npm run step2
 *
 * What to notice:
 * - This is a design pattern, not an API feature: you decide what goes in the prompt and what
 *   stays behind a tool. Here only the short SLA policy is in the system prompt. Tickets,
 *   threads and help articles are reached through four tools.
 * - Watch which tools Claude calls: typically one thread (SUP-1044) and one or two help
 *   articles, instead of 18 threads and the whole help center.
 * - Compare the total tokens and cost with step 1. There are more calls (one per turn), but
 *   each one is small. The answer should be as good or better, because the context is focused.
 * - Good tool design makes this work: summaries first (get_recent_tickets, search_help_center),
 *   details on request (get_ticket_thread, get_help_article).
 */
import Anthropic from "@anthropic-ai/sdk";
import { loadEnv } from "./env.js";
import { loadEffort, loadModel, loadPrompt } from "./prompts.js";
import { loadTools, runTool, slaPolicy } from "./tools.js";
import { Usage } from "./usage.js";

loadEnv(); // loads the repo-root .env if present (optional)
const MODEL = loadModel("Exc_02"); // "## Model" in prompts/Exc_02.md, else CLAUDE_MODEL in .env
const EFFORT = loadEffort("Exc_02"); // "## Effort" in prompts/Exc_02.md, else CLAUDE_EFFORT in .env
const SYSTEM_PROMPT = loadPrompt("Exc_02", "System Prompt");
const QUESTION = loadPrompt("Exc_02", "Question");
const TOOLS = loadTools();
const MAX_TURNS = 10;

const client = new Anthropic();
const system = `${SYSTEM_PROMPT}\n\n<sla_policy>\n${slaPolicy()}\n</sla_policy>`; // only what every answer needs
console.log(`System prompt: ${system.length.toLocaleString("en-US")} characters, plus ${TOOLS.length} tools`);
console.log(`USER: ${QUESTION}\n`);
const messages: Anthropic.MessageParam[] = [{ role: "user", content: QUESTION }];
const usage = new Usage(MODEL);
let final: Anthropic.Message | undefined;

for (let turn = 1; turn <= MAX_TURNS; turn++) {
  const response = await client.messages.create({
    model: MODEL,
    max_tokens: 16000,
    output_config: { effort: EFFORT },
    system,
    tools: TOOLS,
    messages,
  });
  const call = usage.add(response.usage);
  const context = call.input + call.cache_read + call.cache_write;
  console.log(`[turn ${turn}] stop_reason = ${response.stop_reason}, input tokens = ${context.toLocaleString("en-US")}`);
  messages.push({ role: "assistant", content: response.content });
  if (response.stop_reason !== "tool_use") {
    final = response;
    break;
  }

  const results: Anthropic.ToolResultBlockParam[] = [];
  for (const block of response.content) {
    if (block.type !== "tool_use") continue;
    try {
      const output = runTool(block.name, block.input);
      results.push({ type: "tool_result", tool_use_id: block.id, content: output });
      console.log(`  -> ${block.name}(${JSON.stringify(block.input)})  <- ${output.length.toLocaleString("en-US")} characters loaded`);
    } catch (err) {
      // report the failure to Claude instead of crashing
      const message = `Error: ${(err as Error).message}`;
      results.push({ type: "tool_result", tool_use_id: block.id, content: message, is_error: true });
      console.log(`  -> ${block.name}(${JSON.stringify(block.input)})  <- ${message}`);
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
  console.log(`\nJust in time: ${usage.summary()}`);
} else {
  console.log(`[stopped: no final answer after ${MAX_TURNS} turns]`);
}
