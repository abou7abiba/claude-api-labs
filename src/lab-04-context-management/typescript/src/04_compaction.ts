/**
 * Step 4: server-side compaction. A long triage session that outgrows its context.
 *
 * Run:  npm run step4
 *
 * What to notice:
 * - One conversation triages every open ticket of the week, one after another. Each ticket's
 *   thread is about 5,000 tokens, so the context grows by that much per ticket.
 * - `context_management: { edits: [{ type: "compact_20260112", trigger: ... }] }` (beta
 *   `compact-2026-01-12`) lets the server summarize old turns when the input passes the
 *   trigger. The trigger here is 50,000 tokens, the minimum (the default is 150,000).
 * - When it fires, the response starts with a `compaction` block. Append `response.content` as
 *   usual: on later requests the API ignores everything before that block. Watch the context
 *   size drop after the COMPACTION line, while your `messages` list keeps growing.
 * - The Final Question asks about every ticket of the session. The early ones are only in the
 *   summary now: check what survived and what didn't.
 * - Top-level `cache_control` caches the conversation so far, so each new request pays full
 *   price only for what it adds. Compaction and caching work together.
 * - Cost: about 25 API calls and ~600,000 input tokens, mostly cache reads. Exc_04.md
 *   sets the model (Haiku 5.5) and effort (low) to keep it cheap.
 */
import Anthropic from "@anthropic-ai/sdk";
import { loadEnv } from "./env.js";
import { loadEffort, loadModel, loadPrompt, loadPrompts } from "./prompts.js";
import { loadTools, openTicketIds, runTool } from "./tools.js";
import { Usage } from "./usage.js";

loadEnv(); // loads the repo-root .env if present (optional)
const MODEL = loadModel("Exc_04"); // "## Model" in prompts/Exc_04.md, else CLAUDE_MODEL in .env
const EFFORT = loadEffort("Exc_04"); // "## Effort" in prompts/Exc_04.md, else CLAUDE_EFFORT in .env
const SYSTEM_PROMPT = loadPrompt("Exc_04", "System Prompt");
const TRIAGE_REQUEST = loadPrompt("Exc_04", "Triage Request");
const FINAL_QUESTION = loadPrompt("Exc_04", "Final Question");
// Optional: replaces (not extends) the default summarization prompt.
const sections = loadPrompts("Exc_04");
const INSTRUCTIONS = Object.entries(sections).find(([k]) => k.toLowerCase() === "compaction instructions")?.[1];
const TOOLS = loadTools("get_ticket_thread");
const TRIGGER_TOKENS = 50_000; // the minimum allowed value

const COMPACT: Anthropic.Beta.BetaCompact20260112Edit = {
  type: "compact_20260112",
  trigger: { type: "input_tokens", value: TRIGGER_TOKENS },
  ...(INSTRUCTIONS ? { instructions: INSTRUCTIONS } : {}),
};
const n = (x: number) => x.toLocaleString("en-US");

const client = new Anthropic();
const messages: Anthropic.Beta.BetaMessageParam[] = [];
const usage = new Usage(MODEL);
let compactions = 0;
const requests = [...openTicketIds().map((t) => TRIAGE_REQUEST.replace("{ticket_id}", t)), FINAL_QUESTION];
console.log(`Triage session: ${requests.length - 1} tickets, compaction trigger at ${n(TRIGGER_TOKENS)} input tokens\n`);

for (const request of requests) {
  console.log(`USER: ${request.split("\n")[0]}`);
  messages.push({ role: "user", content: request });
  let response: Anthropic.Beta.BetaMessage;
  while (true) {
    // the agent loop for this request
    response = await client.beta.messages.create({
      betas: ["compact-2026-01-12"],
      model: MODEL,
      max_tokens: 16000,
      output_config: { effort: EFFORT },
      system: SYSTEM_PROMPT,
      tools: TOOLS,
      cache_control: { type: "ephemeral" }, // cache the growing conversation
      context_management: { edits: [COMPACT] },
      messages,
    });
    const call = usage.add(response.usage);
    const context = call.input + call.cache_write + call.cache_read;
    console.log(`  context ${n(context).padStart(7)} tokens | ${String(messages.length).padStart(3)} messages kept client-side | stop_reason = ${response.stop_reason}`);

    for (const block of response.content) {
      if (block.type === "compaction") {
        compactions += 1;
        const summary = block.content ?? "(no summary: compaction failed, the earlier messages are kept)";
        console.log(`  *** COMPACTION #${compactions}: earlier turns replaced by a ${n(summary.length)}-character summary:`);
        console.log(`      ${summary.slice(0, 300).replace(/\n/g, " ")}${summary.length > 300 ? "..." : ""}`);
      }
    }
    for (const it of response.usage.iterations ?? []) {
      if (it.type === "compaction") {
        // not included in the top-level usage
        usage.add(it);
        console.log(`      (summarizing cost ${n(it.input_tokens + it.cache_read_input_tokens)} input + ${n(it.output_tokens)} output tokens)`);
      }
    }

    messages.push({ role: "assistant", content: response.content }); // keeps the compaction block
    if (response.stop_reason !== "tool_use") break;
    const results: Anthropic.Beta.BetaToolResultBlockParam[] = [];
    for (const block of response.content) {
      if (block.type !== "tool_use") continue;
      let output: string;
      try {
        output = runTool(block.name, block.input);
        results.push({ type: "tool_result", tool_use_id: block.id, content: output });
      } catch (err) {
        output = `Error: ${(err as Error).message}`;
        results.push({ type: "tool_result", tool_use_id: block.id, content: output, is_error: true });
      }
      console.log(`  -> ${block.name}(${JSON.stringify(block.input)})  <- ${n(output.length)} characters`);
    }
    messages.push({ role: "user", content: results });
  }

  const text = response.content
    .filter((b): b is Anthropic.Beta.BetaTextBlock => b.type === "text")
    .map((b) => b.text)
    .join("")
    .trim();
  console.log(`CLAUDE: ${text}\n`);
}

console.log(`Compactions: ${compactions}. Session total: ${usage.summary()}`);
