/**
 * Step 3: a multi-turn chat in the terminal.
 *
 * Run:  npm run step3      (type 'exit' or press Enter on an empty line to quit)
 *
 * What to notice:
 * - The API is stateless. You send the whole conversation every time.
 * - Turns alternate between user and assistant. Append the assistant's full `response.content`
 *   (thinking blocks included), not just its text, so the next turn sees the history exactly
 *   as Claude produced it.
 * - Input tokens grow each turn because the history grows.
 */
import Anthropic from "@anthropic-ai/sdk";
import * as readline from "node:readline/promises";
import { stdin as input, stdout as output } from "node:process";
import { loadEnv } from "./env.js";
import { loadEffort, loadModel, loadPrompt } from "./prompts.js";

loadEnv(); // loads the repo-root .env if present (optional)
const MODEL = loadModel("Exc_03"); // "## Model" in prompts/Exc_03.md, else CLAUDE_MODEL in .env
const EFFORT = loadEffort("Exc_03"); // "## Effort" in prompts/Exc_03.md, else CLAUDE_EFFORT in .env
const SYSTEM_PROMPT = loadPrompt("Exc_03", "System Prompt");

const client = new Anthropic();
const history: Anthropic.MessageParam[] = [];
const rl = readline.createInterface({ input, output });

console.log("Chat with Claude. Type 'exit' to quit.\n");
while (true) {
  const userText = (await rl.question("you> ")).trim();
  if (["", "exit", "quit"].includes(userText)) break;

  history.push({ role: "user", content: userText });
  const response = await client.messages.create({
    model: MODEL,
    max_tokens: 16000,
    output_config: { effort: EFFORT },
    system: SYSTEM_PROMPT,
    messages: history,
  });
  history.push({ role: "assistant", content: response.content });

  const reply = response.content
    .filter((block): block is Anthropic.TextBlock => block.type === "text")
    .map((block) => block.text)
    .join("");
  console.log(`claude> ${reply}`);
  console.log(
    `        [turn ${history.length / 2}: ${response.usage.input_tokens} in / ` +
      `${response.usage.output_tokens} out]\n`,
  );
}
rl.close();
