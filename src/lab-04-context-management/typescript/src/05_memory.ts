/**
 * Step 5: the memory tool. Context that survives from one session to the next.
 *
 * Run:  npm run step5 -- 1        (session 1: give preferences, start the work)
 *       npm run step5 -- 2        (session 2: a brand-new conversation that continues it)
 *       npm run step5 -- reset    (delete the memory directory and start over)
 *
 * What to notice:
 * - `{ type: "memory_20250818", name: "memory" }` gives Claude a /memories directory it can
 *   view, create, edit, rename and delete files in, through tool calls.
 * - You own the storage. `betaMemoryTool(handlers)` wires the tool to your handlers; here they
 *   are in memoryStore.ts and keep plain files in ../memory/memories/ (the same folder as the
 *   Python version). Swap them for a database or an encrypted store.
 * - The API adds a system instruction telling Claude to view its memory directory first. In
 *   session 1 it finds nothing and writes notes; in session 2 it reads them back. The two
 *   sessions share no messages: only the memory files connect them.
 * - Read the files in ../memory/memories/ between the sessions. They are plain text you can
 *   inspect, edit, or delete.
 * - Never let an agent store secrets in memory, and give each user their own memory directory.
 */
import Anthropic from "@anthropic-ai/sdk";
import { betaTool } from "@anthropic-ai/sdk/helpers/beta/json-schema";
import { betaMemoryTool } from "@anthropic-ai/sdk/helpers/beta/memory";
import { existsSync, readdirSync, readFileSync, rmSync } from "node:fs";
import { join, relative, sep } from "node:path";
import { loadEnv } from "./env.js";
import { localMemoryStore } from "./memoryStore.js";
import { loadEffort, loadModel, loadPrompt } from "./prompts.js";
import { LAB_DIR, loadTools, runTool } from "./tools.js";

loadEnv(); // loads the repo-root .env if present (optional)
const MODEL = loadModel("Exc_05"); // "## Model" in prompts/Exc_05.md, else CLAUDE_MODEL in .env
const EFFORT = loadEffort("Exc_05"); // "## Effort" in prompts/Exc_05.md, else CLAUDE_EFFORT in .env
const SYSTEM_PROMPT = loadPrompt("Exc_05", "System Prompt");
const MEMORY_DIR = join(LAB_DIR, "memory"); // the files live in memory/memories/

// The support tools, as runnable tools (as in Lab 02 step 4).
const SUPPORT_TOOLS = loadTools().map((tool) =>
  betaTool({
    name: tool.name,
    description: tool.description ?? "",
    inputSchema: tool.input_schema as { type: "object" },
    strict: tool.strict,
    run: (input) => runTool(tool.name, input),
  }),
);

function showMemory(): void {
  const root = join(MEMORY_DIR, "memories");
  const files = existsSync(root)
    ? readdirSync(root, { recursive: true, withFileTypes: true })
        .filter((e) => e.isFile())
        .map((e) => join(e.parentPath, e.name))
        .sort()
    : [];
  console.log(`\nMemory directory (memory/memories): ${files.length} file(s)`);
  for (const file of files) {
    console.log(`--- /memories/${relative(root, file).split(sep).join("/")}`);
    console.log(readFileSync(file, "utf8").trimEnd());
  }
}

const arg = process.argv[2] ?? "";
if (arg === "reset") {
  rmSync(MEMORY_DIR, { recursive: true, force: true });
  console.log("Deleted memory/. Run session 1 again.");
  process.exit(0);
}
if (arg !== "1" && arg !== "2") {
  console.error("Usage: npm run step5 -- 1 | 2 | reset");
  process.exit(1);
}

const question = loadPrompt("Exc_05", `Session ${arg}`);
const memory = betaMemoryTool(localMemoryStore(MEMORY_DIR));
const client = new Anthropic();
console.log(`SESSION ${arg} (a new conversation)\nUSER: ${question}\n`);

const runner = client.beta.messages.toolRunner({
  model: MODEL,
  max_tokens: 16000,
  output_config: { effort: EFFORT },
  system: SYSTEM_PROMPT,
  tools: [memory, ...SUPPORT_TOOLS],
  messages: [{ role: "user", content: question }],
});

let turn = 0;
let final: Anthropic.Beta.BetaMessage | undefined;
for await (const message of runner) {
  console.log(`[turn ${++turn}] stop_reason = ${message.stop_reason}`);
  for (const block of message.content) {
    if (block.type === "tool_use" && block.name === "memory") {
      const command = block.input as { command?: string; path?: string; old_path?: string };
      console.log(`  -> memory.${command.command}(${command.path ?? command.old_path ?? ""})`);
    } else if (block.type === "tool_use") {
      console.log(`  -> ${block.name}(${JSON.stringify(block.input)})`);
    }
  }
  final = message;
}

if (final) {
  const text = final.content
    .filter((b): b is Anthropic.Beta.BetaTextBlock => b.type === "text")
    .map((b) => b.text)
    .join("");
  console.log(`\nCLAUDE:\n${text}`);
}
showMemory();
