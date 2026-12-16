/**
 * Step 2: shape the response with a system prompt, effort and thinking display.
 *
 * Run:  npm run step2
 *
 * What to notice:
 * - `system` sets the role, tone and rules. It sits outside the `messages` list.
 * - `output_config.effort` (low | medium | high | xhigh | max) trades depth for tokens and
 *   latency. The default on claude-opus-5-5 is "medium".
 * - On claude-opus-5-5 Claude always thinks before it answers (adaptive thinking). By default
 *   the thinking text comes back empty. `display: "summarized"` returns a readable summary of it.
 */
import Anthropic from "@anthropic-ai/sdk";
import { loadEnv } from "./env.js";
import { loadModel, loadPrompt } from "./prompts.js";

loadEnv(); // loads the repo-root .env if present (optional)
const MODEL = loadModel("Exc_02"); // "## Model" in prompts/Exc_02.md, else CLAUDE_MODEL in .env

const SYSTEM_PROMPT = loadPrompt("Exc_02", "System Prompt");
const QUESTION = loadPrompt("Exc_02", "Question");

type Effort = NonNullable<Anthropic.OutputConfig["effort"]>;

async function ask(client: Anthropic, effort: Effort): Promise<void> {
  const started = performance.now();
  const response = await client.messages.create({
    model: MODEL,
    max_tokens: 16000,
    system: SYSTEM_PROMPT,
    thinking: { type: "adaptive", display: "summarized" },
    output_config: { effort },
    messages: [{ role: "user", content: QUESTION }],
  });
  const elapsed = ((performance.now() - started) / 1000).toFixed(1);

  console.log(
    `\n===== effort=${effort}  (${elapsed}s, ${response.usage.output_tokens} output tokens) =====`,
  );
  for (const block of response.content) {
    if (block.type === "thinking" && block.thinking) {
      console.log(`[thinking summary]\n${block.thinking}\n`);
    } else if (block.type === "text") {
      console.log(block.text);
    }
  }
}

const client = new Anthropic();
for (const effort of ["low", "high"] as const) {
  await ask(client, effort);
}
