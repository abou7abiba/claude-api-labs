/**
 * Step 5: handle errors, stop reasons and refusals the way production code does.
 *
 * Run:  npm run step5
 *
 * What to notice:
 * - Catch errors from the most specific to the most general, so you know which failure it
 *   was. The SDK already retries rate limits, overloads and connection errors (2 retries by
 *   default), so you don't need your own retry loop.
 * - A successful (HTTP 200) response can still be incomplete. Check `stop_reason`:
 *     end_turn   -> Claude finished
 *     max_tokens -> the output was cut off at your limit
 *     refusal    -> a safety classifier declined the request
 * - Server-side fallbacks (beta): with `fallbacks: "default"`, a refused request is re-run on a
 *   suitable fallback model inside the same call.
 */
import Anthropic from "@anthropic-ai/sdk";
import { loadEnv } from "./env.js";
import { loadEffort, loadModel, loadPrompt } from "./prompts.js";

loadEnv(); // loads the repo-root .env if present (optional)
const MODEL = loadModel("Exc_05"); // "## Model" in prompts/Exc_05.md, else CLAUDE_MODEL in .env
const EFFORT = loadEffort("Exc_05"); // "## Effort" in prompts/Exc_05.md, else CLAUDE_EFFORT in .env
const TRUNCATION_QUESTION = loadPrompt("Exc_05", "Truncation Question");
const ERROR_QUESTION = loadPrompt("Exc_05", "Error Question");
const FALLBACK_QUESTION = loadPrompt("Exc_05", "Fallback Question");

function describeStop(response: Anthropic.Message | Anthropic.Beta.BetaMessage): void {
  switch (response.stop_reason) {
    case "end_turn":
      console.log("Completed normally.");
      break;
    case "max_tokens":
      console.log("Truncated: raise max_tokens or ask for a shorter answer.");
      break;
    case "refusal":
      console.log(`Refused (category: ${response.stop_details?.category ?? "n/a"}).`);
      break;
    default:
      console.log(`Stopped with: ${response.stop_reason}`);
  }
}

const client = new Anthropic();

// 1) Force a truncation: max_tokens is far too small for the request.
console.log("== 1. Truncated response ==");
const truncated = await client.messages.create({
  model: MODEL,
  max_tokens: 50,
  output_config: { effort: EFFORT },
  messages: [{ role: "user", content: TRUNCATION_QUESTION }],
});
describeStop(truncated);

// 2) Trigger an API error on purpose: this model id does not exist.
console.log("\n== 2. API error handling ==");
try {
  await client.messages.create({
    model: "claude-does-not-exist",
    max_tokens: 100,
    output_config: { effort: EFFORT },
    messages: [{ role: "user", content: ERROR_QUESTION }],
  });
} catch (err) {
  if (err instanceof Anthropic.AuthenticationError) {
    console.log("401: check ANTHROPIC_API_KEY or run `ant auth login`.");
  } else if (err instanceof Anthropic.NotFoundError) {
    console.log(`404 not found: ${err.message}`);
  } else if (err instanceof Anthropic.BadRequestError) {
    console.log(`400 bad request: ${err.message}`);
  } else if (err instanceof Anthropic.RateLimitError) {
    console.log("429: rate limited, even after the SDK's automatic retries.");
  } else if (err instanceof Anthropic.APIConnectionError) {
    console.log("Network problem: could not reach the API.");
  } else if (err instanceof Anthropic.APIError) {
    console.log(`Other API error ${err.status}: ${err.message}`);
  } else {
    throw err;
  }
}

// 3) Opt in to server-side refusal fallbacks (beta endpoint + beta flag).
console.log("\n== 3. Request with refusal fallbacks enabled ==");
const response = await client.beta.messages.create({
  model: MODEL,
  max_tokens: 16000,
  output_config: { effort: EFFORT },
  betas: ["server-side-fallback-2026-07-01"],
  fallbacks: "default",
  messages: [{ role: "user", content: FALLBACK_QUESTION }],
});
for (const block of response.content) {
  if (block.type === "fallback") {
    console.log(`${block.from.model} declined; ${block.to.model} continued.`);
  } else if (block.type === "text") {
    console.log(block.text);
  }
}
console.log(`Served by: ${response.model}`);
describeStop(response);
