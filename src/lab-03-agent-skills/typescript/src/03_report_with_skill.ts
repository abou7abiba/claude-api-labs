/**
 * Step 3: the same question, with the weekly-ticket-report skill loaded.
 *
 * Run:  npm run step3      (run step 1 first, to upload the skill)
 *
 * What to notice:
 * - A skill runs inside a code execution container. A request needs two things for that:
 *     container: { skills: [{ type: "custom", skill_id: ..., version: "latest" }] }
 *     tools: [..., { type: "code_execution_20260521", name: "code_execution" }]
 * - Progressive disclosure: up front, Claude only sees the skill's name and description. When
 *   the question matches, Claude reads SKILL.md, then the files it points to. Watch for the
 *   `server_tool_use` lines that open the skill's files and run its script.
 * - Your own tool still works as before: Claude calls get_recent_tickets, your code runs it,
 *   and Claude copies the result into the container to run the skill's script on it.
 * - The container lives across turns: send back the container id you received on every later
 *   request, or the next turn starts in a fresh, empty container.
 * - `pause_turn` means the server paused a long turn. Send the conversation back as it is and
 *   Claude continues.
 * - Compare with step 2: same prompts, same data. The report now follows your SLA policy,
 *   escalation rules and template, every run.
 */
import Anthropic from "@anthropic-ai/sdk";
import { loadEnv } from "./env.js";
import { loadEffort, loadModel, loadPrompt } from "./prompts.js";
import { findSkill, skillName } from "./skillHelpers.js";
import { loadTools, runTool } from "./tools.js";

loadEnv(); // loads the repo-root .env if present (optional)
const MODEL = loadModel("Exc_03"); // "## Model" in prompts/Exc_03.md, else CLAUDE_MODEL in .env
const EFFORT = loadEffort("Exc_03"); // "## Effort" in prompts/Exc_03.md, else CLAUDE_EFFORT in .env
const SYSTEM_PROMPT = loadPrompt("Exc_03", "System Prompt");
const QUESTION = loadPrompt("Exc_03", "Question");
const MAX_TURNS = 15;

// Your tool, plus code execution: the sandbox where the skill's files live and its script runs.
const TOOLS: Anthropic.ToolUnion[] = [...loadTools(), { type: "code_execution_20260521", name: "code_execution" }];

const short = (value: unknown, limit = 110): string => {
  const line = String(typeof value === "string" ? value : JSON.stringify(value)).split(/\s+/).join(" ");
  return line.length <= limit ? line : `${line.slice(0, limit - 3)}...`;
};

const client = new Anthropic();
const skill = await findSkill(client);
if (skill === undefined) {
  console.error(`Skill "${skillName()}" not found in your workspace. Run step 1 first.`);
  process.exit(1);
}
const skills: Anthropic.SkillParams[] = [{ type: "custom", skill_id: skill.id, version: "latest" }];
let container: Anthropic.ContainerParams = { skills };

console.log(`Skill: ${skill.display_name} (${skill.id})`);
console.log(`USER: ${QUESTION}\n`);
const messages: Anthropic.MessageParam[] = [{ role: "user", content: QUESTION }];
let inputTokens = 0;
let outputTokens = 0;
let final: Anthropic.Message | undefined;

for (let turn = 1; turn <= MAX_TURNS; turn++) {
  const response = await client.messages.create({
    model: MODEL,
    max_tokens: 16000,
    output_config: { effort: EFFORT },
    thinking: { type: "adaptive", display: "summarized" },
    system: SYSTEM_PROMPT,
    container,
    tools: TOOLS,
    messages,
  });
  inputTokens += response.usage.input_tokens;
  outputTokens += response.usage.output_tokens;
  if (response.container && response.container.id !== container.id) {
    container = { id: response.container.id, skills }; // reuse it on every later turn
    console.log(`(container ${response.container.id})`);
  }
  console.log(`[turn ${turn}] stop_reason = ${response.stop_reason}`);
  messages.push({ role: "assistant", content: response.content });

  const results: Anthropic.ToolResultBlockParam[] = [];
  for (const block of response.content) {
    if (block.type === "thinking" && block.thinking) {
      console.log(`  Thinking: ${short(block.thinking, 200)}`);
    } else if (block.type === "tool_use") {
      // your tool: run it here
      console.log(`  -> ${block.name}(${JSON.stringify(block.input)})  (your tool)`);
      try {
        const output = runTool(block.name, block.input);
        results.push({ type: "tool_result", tool_use_id: block.id, content: output });
        console.log(`  <- ${JSON.parse(output).count} tickets`);
      } catch (err) {
        const message = `Error: ${(err as Error).message}`;
        results.push({ type: "tool_result", tool_use_id: block.id, content: message, is_error: true });
        console.log(`  <- ${message}`);
      }
    } else if (block.type === "server_tool_use") {
      // code execution: already ran in the container
      const input = block.input as Record<string, unknown>;
      const detail = input.command ?? input.code ?? input.path ?? input;
      const note = String(detail).includes("SKILL.md") ? "  <- reading the skill" : "";
      console.log(`  -> [container] ${block.name}: ${short(detail)}${note}`);
    } else if (block.type.endsWith("_tool_result")) {
      const content = (block as { content?: Record<string, unknown> }).content ?? {};
      const output = ["stdout", "stderr", "content", "error_code"].map((f) => content[f]).find((v) => v) ?? "";
      console.log(`     <- ${short(output)}`);
    }
  }

  if (response.stop_reason === "tool_use") {
    messages.push({ role: "user", content: results });
  } else if (response.stop_reason !== "pause_turn") {
    // pause_turn: send it back as is to continue
    final = response;
    break;
  }
}

if (final) {
  const text = final.content
    .filter((b): b is Anthropic.TextBlock => b.type === "text")
    .map((b) => b.text)
    .join("");
  console.log(`\nCLAUDE:\n${text}`);
  console.log(`\nTokens: ${inputTokens} in, ${outputTokens} out`);
} else {
  console.log(`[stopped: no final answer after ${MAX_TURNS} turns]`);
}
