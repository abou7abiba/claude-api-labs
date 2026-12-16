/**
 * Step 3: several tools, parallel calls and failing tools, all in the same loop.
 *
 * Run:  npm run step3
 *
 * What to notice:
 * - Claude now has two tools (`get_weather` for today, `get_forecast` for the coming days). It
 *   picks between them using their descriptions in prompts/tools.json.
 * - When lookups don't depend on each other, Claude asks for several in ONE turn (parallel tool
 *   use). Run them all, then return every result together in a single user message.
 * - Denver isn't in the fake data, so that call fails. The loop sends the error back with
 *   `is_error: true`, and Claude works around the missing data instead of the program crashing.
 * - The loop code is the same as step 2's. Only the tools and the prompt changed. Most agent
 *   behaviour comes from the tools and the prompt, not the loop.
 */
import Anthropic from "@anthropic-ai/sdk";
import { loadEnv } from "./env.js";
import { loadEffort, loadModel, loadPrompt } from "./prompts.js";
import { loadTools, runTool } from "./tools.js";

loadEnv(); // loads the repo-root .env if present (optional)
const MODEL = loadModel("Exc_03"); // "## Model" in prompts/Exc_03.md, else CLAUDE_MODEL in .env
const EFFORT = loadEffort("Exc_03"); // "## Effort" in prompts/Exc_03.md, else CLAUDE_EFFORT in .env
const SYSTEM_PROMPT = loadPrompt("Exc_03", "System Prompt");
const QUESTION = loadPrompt("Exc_03", "Question");
const TOOLS = loadTools(); // every tool in tools.json
const MAX_TURNS = 10;

async function runAgent(client: Anthropic, question: string): Promise<string> {
  const messages: Anthropic.MessageParam[] = [{ role: "user", content: question }];
  let totalToolCalls = 0;

  for (let turn = 1; turn <= MAX_TURNS; turn++) {
    const response = await client.messages.create({
      model: MODEL,
      max_tokens: 16000,
      output_config: { effort: EFFORT },
      system: SYSTEM_PROMPT,
      tools: TOOLS,
      messages,
    });
    messages.push({ role: "assistant", content: response.content });

    const toolUses = response.content.filter(
      (b): b is Anthropic.ToolUseBlock => b.type === "tool_use",
    );
    console.log(
      `[turn ${turn}] stop_reason = ${response.stop_reason}, tool calls this turn = ${toolUses.length}`,
    );

    if (response.stop_reason === "end_turn") {
      console.log(`\n[${turn} turns, ${totalToolCalls} tool calls]`);
      return response.content
        .filter((b): b is Anthropic.TextBlock => b.type === "text")
        .map((b) => b.text)
        .join("");
    }
    if (response.stop_reason !== "tool_use") {
      return `[stopped early: stop_reason=${response.stop_reason}]`;
    }

    const results: Anthropic.ToolResultBlockParam[] = [];
    for (const block of toolUses) {
      totalToolCalls++;
      console.log(`  -> ${block.name}(${JSON.stringify(block.input)})`);
      try {
        const output = runTool(block.name, block.input);
        results.push({ type: "tool_result", tool_use_id: block.id, content: output });
        console.log(`  <- ${output.replaceAll("\n", "\n     ")}`);
      } catch (err) {
        const output = `Error: ${(err as Error).message}`;
        results.push({ type: "tool_result", tool_use_id: block.id, content: output, is_error: true });
        console.log(`  <- [is_error] ${output}`);
      }
    }

    messages.push({ role: "user", content: results }); // ALL results, ONE message
  }
  return `[stopped: no final answer after ${MAX_TURNS} turns]`;
}

const client = new Anthropic();
console.log(`USER: ${QUESTION}\n`);
const answer = await runAgent(client, QUESTION);
console.log(`\nCLAUDE:\n${answer}`);
