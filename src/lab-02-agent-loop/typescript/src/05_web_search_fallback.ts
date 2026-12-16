/**
 * Step 5: add a server tool (web search) as a fallback for cities your own tools don't know.
 *
 * Run:  npm run step5
 *
 * What to notice:
 * - `web_search` is a *server tool*: Anthropic runs it during the API call. Your code only adds
 *   its definition to `tools`. There is no function to write and nothing for the runner to run.
 * - In the output, your tools show as `tool_use` (the runner runs them), and web search shows as
 *   `server_tool_use` followed by a `web_search_tool_result`, both inside the same response.
 * - The order (your tools first, web search only after "No weather data") comes from the system
 *   prompt in Exc_05.md. You can't force it with `tool_choice`, so the script checks afterwards
 *   whether Claude followed it.
 * - Compare with step 4: without web search, an unknown city only gets a tool error. Here,
 *   Denver (missing from data/weather.json on purpose) gets real data and cited sources.
 * - Web search must be enabled for your organization in the Claude Console, and every search is
 *   billed on top of tokens. `max_uses` caps the number of searches per request.
 */
import Anthropic from "@anthropic-ai/sdk";
import { betaTool } from "@anthropic-ai/sdk/helpers/beta/json-schema";
import { loadEnv } from "./env.js";
import { loadEffort, loadModel, loadPrompt } from "./prompts.js";
import { loadTools, runTool } from "./tools.js";

loadEnv(); // loads the repo-root .env if present (optional)
const MODEL = loadModel("Exc_05"); // "## Model" in prompts/Exc_05.md, else CLAUDE_MODEL in .env
const EFFORT = loadEffort("Exc_05"); // "## Effort" in prompts/Exc_05.md, else CLAUDE_EFFORT in .env
const SYSTEM_PROMPT = loadPrompt("Exc_05", "System Prompt");
const QUESTION = loadPrompt("Exc_05", "Question");

// Your own tools, as in step 4: run by the runner, on your machine.
const RUNNABLE_TOOLS = loadTools("get_weather", "get_forecast").map((tool) =>
  betaTool({
    name: tool.name,
    description: tool.description ?? "",
    inputSchema: tool.input_schema as { type: "object" },
    strict: tool.strict,
    run: (input) => runTool(tool.name, input),
  }),
);

// The server tool: a definition only. Anthropic runs the searches.
const WEB_SEARCH: Anthropic.Beta.BetaWebSearchTool20260318 = {
  type: "web_search_20260318",
  name: "web_search",
  max_uses: 3,
};

const client = new Anthropic();
console.log(`USER: ${QUESTION}\n`);

const runner = client.beta.messages.toolRunner({
  model: MODEL,
  max_tokens: 16000,
  output_config: { effort: EFFORT },
  // Thinking text is omitted by default; "summarized" returns a readable summary of it.
  thinking: { type: "adaptive", display: "summarized" },
  system: SYSTEM_PROMPT,
  tools: [...RUNNABLE_TOOLS, WEB_SEARCH],
  messages: [{ role: "user", content: QUESTION }],
});

let turn = 0;
let firstLocalTurn: number | undefined; // first turn that called get_weather / get_forecast
let firstSearchTurn: number | undefined; // first turn that searched the web
let final: Anthropic.Beta.BetaMessage | undefined;
for await (const message of runner) {
  // one assistant message per turn
  console.log(`[turn ${++turn}] stop_reason = ${message.stop_reason}`);
  for (const block of message.content) {
    if (block.type === "thinking" && block.thinking) {
      console.log(`  Thinking: ${block.thinking}`);
    } else if (block.type === "tool_use") {
      firstLocalTurn ??= turn;
      console.log(`  -> ${block.name}(${JSON.stringify(block.input)})  (your tool: the runner runs it)`);
    } else if (block.type === "server_tool_use") {
      firstSearchTurn ??= turn;
      console.log(`  -> ${block.name}(${JSON.stringify(block.input)})  (server tool: Anthropic runs it)`);
    } else if (block.type === "web_search_tool_result") {
      if (Array.isArray(block.content)) {
        for (const result of block.content.slice(0, 3)) console.log(`     <- ${result.title}  ${result.url}`);
      } else {
        console.log(`     <- search error: ${block.content.error_code}`);
      }
    }
  }
  final = message;
}

if (final) {
  const textBlocks = final.content.filter((b): b is Anthropic.Beta.BetaTextBlock => b.type === "text");
  console.log(`\nCLAUDE: ${textBlocks.map((b) => b.text).join("")}`);

  const sources = new Set<string>();
  for (const block of textBlocks) {
    for (const citation of block.citations ?? []) {
      if (citation.type === "web_search_result_location") sources.add(citation.url);
    }
  }
  if (sources.size > 0) console.log(`\nSources:\n${[...sources].sort().map((u) => `  ${u}`).join("\n")}`);

  // Did Claude follow the rule "your tools first, web search only as a fallback"?
  console.log("\nOrder check:");
  if (firstSearchTurn === undefined) {
    console.log("  Claude did not search the web.");
  } else if (firstLocalTurn !== undefined && firstLocalTurn < firstSearchTurn) {
    console.log(
      `  OK: weather/forecast tools first (turn ${firstLocalTurn}), web search later (turn ${firstSearchTurn}).`,
    );
  } else {
    console.log(`  NOT FOLLOWED: Claude searched the web in turn ${firstSearchTurn} before your tools answered.`);
  }
}
