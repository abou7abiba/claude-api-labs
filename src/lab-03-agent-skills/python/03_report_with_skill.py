"""Step 3: the same question, with the weekly-ticket-report skill loaded.

Run:  uv run 03_report_with_skill.py      (run step 1 first, to upload the skill)

What to notice:
- A skill runs inside a code execution container. A request needs two things for that:
    container={"skills": [{"type": "custom", "skill_id": ..., "version": "latest"}]}
    tools=[..., {"type": "code_execution_20260521", "name": "code_execution"}]
- Progressive disclosure: up front, Claude only sees the skill's name and description. When
  the question matches, Claude reads SKILL.md, then the files it points to. Watch for the
  `server_tool_use` lines that open the skill's files and run its script.
- Your own tool still works as before: Claude calls get_recent_tickets, your code runs it, and
  Claude copies the result into the container to run the skill's script on it.
- The container lives across turns: send back the container id you received on every later
  request, or the next turn starts in a fresh, empty container.
- `pause_turn` means the server paused a long turn. Send the conversation back as it is and
  Claude continues.
- Compare with step 2: same prompts, same data. The report now follows your SLA policy,
  escalation rules and template, every run.
"""

import json

import anthropic
from anthropic.types import ContainerParams, MessageParam, SkillParams, ToolResultBlockParam, ToolUnionParam
from dotenv import load_dotenv
from prompts import load_effort, load_model, load_prompt
from skill_helpers import find_skill, skill_name
from tools import load_tools, run_tool

load_dotenv()  # loads the repo-root .env if present (optional)
MODEL = load_model("Exc_03")  # "## Model" in prompts/Exc_03.md, else CLAUDE_MODEL in .env
EFFORT = load_effort("Exc_03")  # "## Effort" in prompts/Exc_03.md, else CLAUDE_EFFORT in .env
SYSTEM_PROMPT = load_prompt("Exc_03", "System Prompt")
QUESTION = load_prompt("Exc_03", "Question")
MAX_TURNS = 15

# Your tool, plus code execution: the sandbox where the skill's files live and its script runs.
TOOLS: list[ToolUnionParam] = [*load_tools(), {"type": "code_execution_20260521", "name": "code_execution"}]


def short(text: object, limit: int = 110) -> str:
    line = " ".join(str(text).split())
    return line if len(line) <= limit else line[: limit - 3] + "..."


def main() -> None:
    client = anthropic.Anthropic()
    skill = find_skill(client)
    if skill is None:
        raise SystemExit(f'Skill "{skill_name()}" not found in your workspace. Run step 1 first.')
    skills: list[SkillParams] = [{"type": "custom", "skill_id": skill.id, "version": "latest"}]
    container: ContainerParams = {"skills": skills}

    print(f"Skill: {skill.display_name} ({skill.id})")
    print(f"USER: {QUESTION}\n")
    messages: list[MessageParam] = [{"role": "user", "content": QUESTION}]
    input_tokens = output_tokens = 0

    for turn in range(1, MAX_TURNS + 1):
        response = client.messages.create(
            model=MODEL,
            max_tokens=16000,
            output_config={"effort": EFFORT},
            thinking={"type": "adaptive", "display": "summarized"},
            system=SYSTEM_PROMPT,
            container=container,
            tools=TOOLS,
            messages=messages,
        )
        input_tokens += response.usage.input_tokens
        output_tokens += response.usage.output_tokens
        if response.container and response.container.id != container.get("id"):
            container = {"id": response.container.id, "skills": skills}  # reuse it on every later turn
            print(f"(container {response.container.id})")
        print(f"[turn {turn}] stop_reason = {response.stop_reason}")
        messages.append({"role": "assistant", "content": response.content})

        results: list[ToolResultBlockParam] = []
        for block in response.content:
            if block.type == "thinking" and block.thinking:
                print(f"  Thinking: {short(block.thinking, 200)}")
            elif block.type == "tool_use":  # your tool: run it here
                print(f"  -> {block.name}({json.dumps(block.input)})  (your tool)")
                try:
                    output = run_tool(block.name, block.input)
                    results.append({"type": "tool_result", "tool_use_id": block.id, "content": output})
                    print(f"  <- {json.loads(output)['count']} tickets")
                except Exception as err:
                    results.append({"type": "tool_result", "tool_use_id": block.id, "content": f"Error: {err}", "is_error": True})
                    print(f"  <- Error: {err}")
            elif block.type == "server_tool_use":  # code execution: already ran in the container
                detail = block.input.get("command") or block.input.get("code") or block.input.get("path") or block.input
                note = "  <- reading the skill" if "SKILL.md" in str(detail) else ""
                print(f"  -> [container] {block.name}: {short(detail)}{note}")
            elif block.type.endswith("_tool_result"):
                content = getattr(block, "content", None)
                output = next((getattr(content, f) for f in ("stdout", "stderr", "content", "error_code") if getattr(content, f, None)), "")
                print(f"     <- {short(output)}")

        if response.stop_reason == "tool_use":
            messages.append({"role": "user", "content": results})
        elif response.stop_reason != "pause_turn":  # pause_turn: send it back as is to continue
            break
    else:
        print(f"[stopped: no final answer after {MAX_TURNS} turns]")
        return

    print("\nCLAUDE:\n" + "".join(block.text for block in response.content if block.type == "text"))
    print(f"\nTokens: {input_tokens} in, {output_tokens} out")


if __name__ == "__main__":
    main()
