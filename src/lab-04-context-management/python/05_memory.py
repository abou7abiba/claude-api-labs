"""Step 5: the memory tool. Context that survives from one session to the next.

Run:  uv run 05_memory.py 1        (session 1: give preferences, start the work)
      uv run 05_memory.py 2        (session 2: a brand-new conversation that continues it)
      uv run 05_memory.py reset    (delete the memory directory and start over)

What to notice:
- `{"type": "memory_20250818", "name": "memory"}` gives Claude a /memories directory it can
  view, create, edit, rename and delete files in, through tool calls.
- You own the storage. Here it is the SDK's BetaLocalFilesystemMemoryTool, which keeps the
  files in ../memory/memories/ on your disk. Subclass BetaAbstractMemoryTool to use a
  database or an encrypted store instead (the TypeScript version implements its own).
- The API adds a system instruction telling Claude to view its memory directory first. In
  session 1 it finds nothing and writes notes; in session 2 it reads them back. The two
  sessions share no messages: only the memory files connect them.
- Read the files in ../memory/memories/ between the sessions. They are plain text you can
  inspect, edit, or delete.
- Never let an agent store secrets in memory, and give each user their own memory directory.
"""

import json
import shutil
import sys

import anthropic
from anthropic import beta_tool
from anthropic.tools.memory import BetaLocalFilesystemMemoryTool
from dotenv import load_dotenv
from prompts import load_effort, load_model, load_prompt
from tools import LAB_DIR, TOOL_FUNCTIONS, load_tools

load_dotenv()  # loads the repo-root .env if present (optional)
MODEL = load_model("Exc_05")  # "## Model" in prompts/Exc_05.md, else CLAUDE_MODEL in .env
EFFORT = load_effort("Exc_05")  # "## Effort" in prompts/Exc_05.md, else CLAUDE_EFFORT in .env
SYSTEM_PROMPT = load_prompt("Exc_05", "System Prompt")
MEMORY_DIR = LAB_DIR / "memory"  # the files live in memory/memories/

# The support tools, as runnable tools (as in Lab 02 step 4).
SUPPORT_TOOLS = [
    beta_tool(
        TOOL_FUNCTIONS[tool["name"]],
        name=tool["name"],
        description=tool.get("description"),
        input_schema=dict(tool["input_schema"]),
        strict=tool.get("strict"),
    )
    for tool in load_tools()
]


def show_memory() -> None:
    root = MEMORY_DIR / "memories"
    files = sorted(p for p in root.rglob("*") if p.is_file()) if root.exists() else []
    print(f"\nMemory directory ({root.relative_to(LAB_DIR)}): {len(files)} file(s)")
    for path in files:
        print(f"--- /memories/{path.relative_to(root).as_posix()}")
        print(path.read_text(encoding="utf-8").rstrip())


def main() -> None:
    arg = sys.argv[1] if len(sys.argv) > 1 else ""
    if arg == "reset":
        shutil.rmtree(MEMORY_DIR, ignore_errors=True)
        print(f"Deleted {MEMORY_DIR.relative_to(LAB_DIR)}. Run session 1 again.")
        return
    if arg not in ("1", "2"):
        raise SystemExit("Usage: uv run 05_memory.py 1 | 2 | reset")

    question = load_prompt("Exc_05", f"Session {arg}")
    memory = BetaLocalFilesystemMemoryTool(base_path=str(MEMORY_DIR))
    client = anthropic.Anthropic()
    print(f"SESSION {arg} (a new conversation)\nUSER: {question}\n")

    runner = client.beta.messages.tool_runner(
        model=MODEL,
        max_tokens=16000,
        output_config={"effort": EFFORT},
        system=SYSTEM_PROMPT,
        tools=[memory, *SUPPORT_TOOLS],
        messages=[{"role": "user", "content": question}],
    )
    final = None
    for turn, message in enumerate(runner, 1):
        print(f"[turn {turn}] stop_reason = {message.stop_reason}")
        for block in message.content:
            if block.type == "tool_use" and block.name == "memory":
                command = dict(block.input) if isinstance(block.input, dict) else {}
                target = command.get("path") or command.get("old_path", "")
                print(f"  -> memory.{command.get('command')}({target})")
            elif block.type == "tool_use":
                print(f"  -> {block.name}({json.dumps(block.input)})")
        final = message

    if final is not None:
        print("\nCLAUDE:\n" + "".join(block.text for block in final.content if block.type == "text"))
    show_memory()


if __name__ == "__main__":
    main()
