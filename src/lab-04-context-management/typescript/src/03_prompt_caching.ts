/**
 * Step 3: prompt caching. Pay full price for the stable part of the prompt once, then reuse it.
 *
 * Run:  npm run step3
 *
 * What to notice:
 * - Three requests, one per unassigned ticket. The system prompt (instructions, SLA policy and
 *   the whole help center, about 2,000 tokens) is identical each time; only the question
 *   changes.
 * - `cache_control: { type: "ephemeral" }` on the system block marks the end of the cached
 *   prefix. Call 1 writes the cache (`cache write`, 1.25x price). Calls 2 and 3 read it
 *   (`cache read`, 0.1x price on Haiku 5.5, 0.05x on Opus 5.5). The cache lives 5 minutes and
 *   each hit resets it.
 * - Caching is a prefix match: tools, then system, then messages. Change one byte in the cached
 *   part (a timestamp, a reordered tool) and the cache misses. Put what varies last.
 * - The projection at the end does the math from the lab text: a stable prompt called 100
 *   times an hour, with and without caching.
 */
import Anthropic from "@anthropic-ai/sdk";
import { loadEnv } from "./env.js";
import { loadEffort, loadModel, loadPrompt } from "./prompts.js";
import { helpCenter, slaPolicy, ticketSummary } from "./tools.js";
import { pricesFor, Usage } from "./usage.js";

loadEnv(); // loads the repo-root .env if present (optional)
const MODEL = loadModel("Exc_03"); // "## Model" in prompts/Exc_03.md, else CLAUDE_MODEL in .env
const EFFORT = loadEffort("Exc_03"); // "## Effort" in prompts/Exc_03.md, else CLAUDE_EFFORT in .env
const SYSTEM_PROMPT = loadPrompt("Exc_03", "System Prompt");
const QUESTION = loadPrompt("Exc_03", "Question");
const TICKETS = ["SUP-1044", "SUP-1053", "SUP-1057"]; // this week's unassigned tickets
const CALLS_PER_HOUR = 100;
const n = (x: number) => x.toLocaleString("en-US");

const client = new Anthropic();
// The stable prefix: identical bytes on every call. The marker caches everything up to here.
const system: Anthropic.TextBlockParam[] = [
  {
    type: "text",
    text: `${SYSTEM_PROMPT}\n\n<sla_policy>\n${slaPolicy()}\n</sla_policy>\n\n<help_center>\n${helpCenter()}\n</help_center>`,
    cache_control: { type: "ephemeral" },
  },
];
const usage = new Usage(MODEL);

console.log(`${"call".padEnd(16)}${"uncached".padStart(10)}${"cache write".padStart(13)}${"cache read".padStart(12)}${"output".padStart(8)}`);
for (const ticketId of TICKETS) {
  const response = await client.messages.create({
    model: MODEL,
    max_tokens: 16000,
    output_config: { effort: EFFORT },
    system,
    messages: [{ role: "user", content: QUESTION.replace("{ticket}", ticketSummary(ticketId)) }],
  });
  const call = usage.add(response.usage);
  console.log(
    `${ticketId.padEnd(16)}${n(call.input).padStart(10)}${n(call.cache_write).padStart(13)}${n(call.cache_read).padStart(12)}${n(call.output).padStart(8)}`,
  );
  const text = response.content
    .filter((b): b is Anthropic.TextBlock => b.type === "text")
    .map((b) => b.text)
    .join("")
    .trim();
  console.log(text ? `    ${text.split("\n")[0].slice(0, 110)}` : "    (no text)");
}

const cost = usage.cost();
const costWithoutCache = usage.costWithoutCache();
const prefix = Math.max(usage.cache_write, usage.perCall.at(-1)?.cache_read ?? 0);
const p = pricesFor(MODEL, prefix);
if (cost === undefined || costWithoutCache === undefined || p === undefined) {
  console.log(`\nNo price known for ${MODEL}: compare the cache read and cache write columns instead.`);
} else {
  console.log(`\nWith caching:    $${cost.toFixed(4)}  on ${MODEL}`);
  console.log(`Without caching: $${costWithoutCache.toFixed(4)}  (the same calls, every token at full input price)`);
}

if (cost === undefined || p === undefined) {
  // no price: nothing more to project
} else if (prefix === 0) {
  console.log("\nNothing was cached. Is the prefix below the model's minimum cacheable length?");
} else {
  const full = (prefix * CALLS_PER_HOUR * p.input) / 1e6;
  const cached = (prefix * p.cache_write + prefix * (CALLS_PER_HOUR - 1) * p.cache_read) / 1e6;
  console.log(
    `\nProjection for the ${n(prefix)}-token stable prefix at ${CALLS_PER_HOUR} calls an hour (input only, one cache write, then hits):`,
  );
  console.log(`  without caching: $${full.toFixed(4)}/hour  ($${(full * 24 * 30).toFixed(2)}/month)`);
  console.log(`  with caching:    $${cached.toFixed(4)}/hour  ($${(cached * 24 * 30).toFixed(2)}/month)`);
}
