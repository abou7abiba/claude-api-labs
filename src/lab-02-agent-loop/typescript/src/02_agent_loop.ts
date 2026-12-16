/**
 * Step 2: the agent loop.
 *
 * Run:  npm run step2
 *
 * What to notice:
 * - Step 1 hard-coded two calls. A real task might need zero, one or ten tool calls, and Claude
 *   decides. So we loop: call Claude; if it asks for tools, run them and send the results back;
 *   repeat until it stops asking.
 * - `stop_reason` drives the loop:
 *     tool_use   -> run the tools and go around again
 *     end_turn   -> Claude is done; the last message holds the answer
 *     max_tokens / refusal / anything else -> stop and report it
 * - A failing tool doesn't crash the loop. Its error goes back to Claude as a `tool_result`
 *   with `is_error: true`, and Claude decides what to do next.
 * - MAX_TURNS is a safety net, so a confused agent can't loop (and bill you) forever.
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
const TOOLS = loadTools("get_weather");
const MAX_TURNS = 10;

async function runAgent(client: Anthropic, question: string): Promise<string> {
  const messages: Anthropic.MessageParam[] = [{ role: "user", content: question }];

  for (let turn = 1; turn <= MAX_TURNS; turn++) {
    const response = await client.messages.create({
      model: MODEL,
      max_tokens: 16000,
      output_config: { effort: EFFORT },
      system: SYSTEM_PROMPT,
      tools: TOOLS,
      messages,
    });
    // Always keep Claude's full turn (thinking and tool_use blocks too) in the history.
    messages.push({ role: "assistant", content: response.content });
    console.log(`[turn ${turn}] stop_reason = ${response.stop_reason}`);

    if (response.stop_reason === "end_turn") {
      return response.content
        .filter((b): b is Anthropic.TextBlock => b.type === "text")
        .map((b) => b.text)
        .join("");
    }
    if (response.stop_reason !== "tool_use") {
      return `[stopped early: stop_reason=${response.stop_reason}]`;
    }

    // Act: run every tool Claude asked for in this turn.
    const results: Anthropic.ToolResultBlockParam[] = [];
    for (const block of response.content) {
      if (block.type !== "tool_use") continue;
      console.log(`  -> ${block.name}(${JSON.stringify(block.input)})`);
      try {
        const output = runTool(block.name, block.input);
        results.push({ type: "tool_result", tool_use_id: block.id, content: output });
        console.log(`  <- ${output}`);
      } catch (err) {
        // Report the failure to Claude instead of crashing.
        const output = `Error: ${(err as Error).message}`;
        results.push({ type: "tool_result", tool_use_id: block.id, content: output, is_error: true });
        console.log(`  <- ${output}`);
      }
    }

    // Observe: hand the results back. All results from one turn go in ONE user message.
    messages.push({ role: "user", content: results });
  }
  return `[stopped: no final answer after ${MAX_TURNS} turns]`;
}

const client = new Anthropic();
console.log(`USER: ${QUESTION}\n`);
const answer = await runAgent(client, QUESTION);
console.log(`\nCLAUDE: ${answer}`);
