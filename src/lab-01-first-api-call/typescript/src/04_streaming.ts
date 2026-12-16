/**
 * Step 4: stream the response as Claude writes it.
 *
 * Run:  npm run step4
 *
 * What to notice:
 * - Streaming shows output token by token. Users see progress right away.
 * - Use streaming for long outputs or large max_tokens: it avoids HTTP timeouts.
 * - `finalMessage()` returns the same Message object a non-streaming call would.
 */
import Anthropic from "@anthropic-ai/sdk";
import { loadEnv } from "./env.js";
import { loadEffort, loadModel, loadPrompt } from "./prompts.js";

loadEnv(); // loads the repo-root .env if present (optional)
const MODEL = loadModel("Exc_04"); // "## Model" in prompts/Exc_04.md, else CLAUDE_MODEL in .env
const EFFORT = loadEffort("Exc_04"); // "## Effort" in prompts/Exc_04.md, else CLAUDE_EFFORT in .env
const QUESTION = loadPrompt("Exc_04", "Question");

const client = new Anthropic();

const stream = client.messages
  .stream({
    model: MODEL,
    max_tokens: 64000,
    output_config: { effort: EFFORT },
    messages: [
      { role: "user", content: QUESTION },
    ],
  })
  .on("text", (text) => process.stdout.write(text));

const final = await stream.finalMessage();

console.log("\n\n--- final message ---");
console.log(`stop_reason:   ${final.stop_reason}`);
console.log(`output tokens: ${final.usage.output_tokens}`);
