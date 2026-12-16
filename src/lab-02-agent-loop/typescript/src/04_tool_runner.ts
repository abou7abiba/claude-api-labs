/**
 * Step 4: let the SDK run the loop with the tool runner (beta).
 *
 * Run:  npm run step4
 *
 * What to notice:
 * - `client.beta.messages.toolRunner(...)` runs the same loop you wrote in step 2: call Claude,
 *   run the requested tools, send the results back, and repeat until Claude stops asking.
 * - You hand it *runnable* tools (a definition plus a `run` function) instead of plain
 *   definitions. Here they are built from the same tools.json and the same functions.
 * - Each iteration yields one assistant message, so you can still watch every turn.
 * - Use the runner when the default loop is all you need. Write the loop yourself (step 2) when
 *   you need control inside it: asking a human before a tool runs, custom logging, stopping on
 *   your own conditions, and so on.
 */
import Anthropic from "@anthropic-ai/sdk";
import { betaTool } from "@anthropic-ai/sdk/helpers/beta/json-schema";
import { loadEnv } from "./env.js";
import { loadEffort, loadModel, loadPrompt } from "./prompts.js";
import { loadTools, runTool } from "./tools.js";

loadEnv(); // loads the repo-root .env if present (optional)
const MODEL = loadModel("Exc_04"); // "## Model" in prompts/Exc_04.md, else CLAUDE_MODEL in .env
const EFFORT = loadEffort("Exc_04"); // "## Effort" in prompts/Exc_04.md, else CLAUDE_EFFORT in .env
const SYSTEM_PROMPT = loadPrompt("Exc_04", "System Prompt");
const QUESTION = loadPrompt("Exc_04", "Question");

// Pair each definition from tools.json with the function that implements it.
const RUNNABLE_TOOLS = loadTools("get_weather", "get_forecast").map((tool) =>
  betaTool({
    name: tool.name,
    description: tool.description ?? "",
    inputSchema: tool.input_schema as { type: "object" },
    strict: tool.strict,
    run: (input) => runTool(tool.name, input),
  }),
);

const client = new Anthropic();
console.log(`USER: ${QUESTION}\n`);

const runner = client.beta.messages.toolRunner({
  model: MODEL,
  max_tokens: 16000,
  output_config: { effort: EFFORT },
  // Thinking text is omitted by default; "summarized" returns a readable summary of it.
  thinking: { type: "adaptive", display: "summarized" },
  system: SYSTEM_PROMPT,
  tools: RUNNABLE_TOOLS,
  messages: [{ role: "user", content: QUESTION }],
});

let turn = 0;
let final: Anthropic.Beta.BetaMessage | undefined;
for await (const message of runner) {
  // one assistant message per turn
  console.log(`[turn ${++turn}] stop_reason = ${message.stop_reason}`);
  for (const block of message.content) {
    if (block.type === "thinking" && block.thinking) {
      console.log(`  Thinking: ${block.thinking}`);
    } else if (block.type === "tool_use") {
      console.log(`  -> ${block.name}(${JSON.stringify(block.input)})  (the runner runs it for you)`);
    }
  }
  final = message;
}

if (final) {
  const text = final.content
    .filter((b): b is Anthropic.Beta.BetaTextBlock => b.type === "text")
    .map((b) => b.text)
    .join("");
  console.log(`\nCLAUDE: ${text}`);
}
