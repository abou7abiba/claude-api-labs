"""Builds every SVG diagram used in the labs' READMEs.

Run from the repo root (pure standard library, no dependencies to install):

    uv run --no-project python tools/diagrams/build.py

Each diagram is a function that returns (output path, Diagram). Edit a function and re-run to
update its SVG. Every teachable node carries data-label / data-explain, so the same SVG also
works as a clickable diagram in an interactive web page.
"""

from pathlib import Path

from svgkit import C, Diagram

ROOT = Path(__file__).resolve().parents[2]


# ---------------------------------------------------------------------------------- helpers
def diamond(d: Diagram, cx: float, cy: float, half: float, text: str, label: str, explain: str) -> None:
    """A decision diamond centred on (cx, cy)."""
    pts = f"{cx},{cy - half} {cx + half},{cy} {cx},{cy + half} {cx - half},{cy}"
    inner = (
        f'<polygon points="{pts}" fill="{C["navy"]}" filter="url(#sh)"/>'
        + d._txt(cx, cy + 5, text, 12.5, "white", "700", "middle")
    )
    d.raw(d._g(label, explain, inner))


def path_arrow(d: Diagram, points: list[tuple[float, float]], data: bool = False) -> None:
    """An orthogonal arrow through the given points."""
    pts = " ".join(f"{x},{y}" for x, y in points)
    if data:
        style = f'stroke="{C["green"]}" stroke-dasharray="5 4" marker-end="url(#arrowG)"'
    else:
        style = f'stroke="{C["navy"]}" marker-end="url(#arrow)"'
    d.raw(f'<polyline points="{pts}" fill="none" stroke-width="1.6" {style}/>')


def label(d: Diagram, x: float, y: float, text: str, anchor: str = "middle", color: str = "slate") -> None:
    d.raw(d._txt(x, y, text, 11, color, "700" if color != "slate" else "400", anchor, halo=True))


def group_box(d: Diagram, x: float, y: float, w: float, h: float, title: str) -> None:
    d.raw(
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="14" fill="#FFFFFF" fill-opacity="0.6" '
        f'stroke="{C["slate"]}" stroke-width="1.2" stroke-dasharray="6 5"/>'
    )
    d.raw(d._txt(x + 16, y + 24, title.upper(), 11, "slate", "700"))


# ---------------------------------------------------------------------------------- diagrams
def agent_loop() -> tuple[Path, Diagram]:
    d = Diagram(960, 540, title="The agent loop: act, observe, repeat", eyebrow="Lab 02")
    d.raw(d._txt(28, 84, "Claude decides, your code acts, and the loop repeats until Claude stops asking for tools.", 13, "slate"))

    user = d.actor(40, 148, "User", explain="Asks the question, for example: What should I wear in Austin today?")
    claude = d.node(
        150, 148, "Claude", "messages.create(messages, tools)", w=230, icon="llm", color="green",
        explain="Each turn, Claude reads the whole conversation and either asks for tools (tool_use) or answers (end_turn). It never runs tools itself.",
    )
    diamond(
        d, 500, 190, 60, "stop_reason?", "stop_reason",
        "Drives the loop. tool_use means run the tools and call Claude again. end_turn means the answer is ready. Anything else (max_tokens, refusal) means stop and report.",
    )
    answer = d.node(
        650, 148, "Final answer", "read the text blocks", w=260, icon="chat", color="navy",
        explain="When stop_reason is end_turn, the last assistant message holds the answer for the user.",
    )
    tools_node = d.node(
        385, 330, "Your code runs the tools", "run_tool() for each tool_use", w=230, icon="gear", color="teal",
        explain="Your code, not Claude, executes each requested tool. A failing tool becomes a tool_result with is_error: true instead of crashing the loop.",
    )
    tools_db = d.database(
        700, 332, "Tools", w=150, h=80,
        explain="get_weather and get_forecast. Hardcoded lookups in this lab; in a real app an API, a database or anything else.",
    )
    d.raw(d._txt(775, 432, "get_weather · get_forecast", 11, "slate", "400", "middle"))

    # 1. question  2. response  3. tool_use  4. tool_result  5. end_turn
    d.arrow(user, claude)
    d.badge(127, 168, "1")
    d.raw(f'<line x1="380" y1="190" x2="440" y2="190" stroke="{C["navy"]}" stroke-width="1.6" marker-end="url(#arrow)"/>')
    d.badge(410, 168, "2")
    path_arrow(d, [(500, 250), (500, 330)])
    d.badge(478, 290, "3")
    label(d, 512, 294, "tool_use", "start", "navy")
    d.raw(f'<line x1="560" y1="190" x2="650" y2="190" stroke="{C["navy"]}" stroke-width="1.6" marker-end="url(#arrow)"/>')
    d.badge(605, 168, "5")
    label(d, 605, 210, "end_turn", "middle", "navy")
    path_arrow(d, [(385, 372), (265, 372), (265, 232)], data=True)
    d.badge(243, 300, "4")
    label(d, 325, 392, "append tool_result(s)")
    label(d, 325, 406, "and call Claude again")
    d.raw(f'<line x1="615" y1="362" x2="700" y2="362" stroke="{C["navy"]}" stroke-width="1.6" marker-end="url(#arrow)"/>')
    d.raw(
        f'<line x1="700" y1="382" x2="615" y2="382" stroke="{C["green"]}" stroke-width="1.6" '
        f'stroke-dasharray="5 4" marker-end="url(#arrowG)"/>'
    )
    label(d, 657, 356, "call")
    label(d, 657, 398, "result")

    d.note(
        40, 448, 430, 70,
        "Stop conditions: end_turn gives the answer. max_tokens or refusal: stop and report. "
        "MAX_TURNS reached: stop. It is the safety net against runaway loops and cost.",
        tint="cream", label="Stop conditions",
        explain="Without a stop condition an agent can loop forever and keep billing you.",
    )
    d.note(
        490, 448, 430, 70,
        "History grows every turn: user question, assistant tool_use, user tool_result, ... "
        "All results from one turn go back in ONE user message.",
        tint="white", label="Conversation history",
        explain="The API is stateless, so the whole conversation is sent on every call.",
    )
    _ = answer, tools_node, tools_db
    return ROOT / "src/lab-02-agent-loop/diagrams/agent-loop.svg", d


def skill_flow() -> tuple[Path, Diagram]:
    d = Diagram(960, 540, title="How Claude loads and uses a skill", eyebrow="Lab 03")
    d.raw(d._txt(28, 84, "The tool brings the data. The skill brings your team's know-how, and Claude only opens it when the task needs it.", 13, "slate"))

    user = d.actor(36, 150, "Support lead", explain="Asks: Give me this week's support ticket status report.")
    claude = d.node(
        170, 150, "Claude", "sees each skill's name + description", w=250, icon="llm", color="green",
        explain="Up front, Claude only knows that a weekly-ticket-report skill exists and when to use it. It decides to open the skill because the question matches the description.",
    )
    code = d.node(
        170, 340, "Your code", "runs get_recent_tickets", w=250, icon="gear", color="teal",
        explain="A normal client tool, as in Lab 02: Claude asks for it, your code runs it and returns the tickets as JSON.",
    )
    d.database(36, 342, "Helpdesk", w=110, h=80, explain="data/tickets.json in this lab. In a real app, your helpdesk's API.")
    d.raw(d._txt(91, 442, "data/tickets.json", 11, "slate", "400", "middle"))

    group_box(d, 480, 110, 450, 330, "Code execution container")
    d.node(500, 148, "SKILL.md", "frontmatter + the steps to follow", w=410, h=76, icon="doc", color="green",
           explain="The skill's entry point. Its name and description are always visible to Claude; the body is read only when the skill is used.")
    d.node(500, 244, "reference/", "sla_policy.md · report_template.md", w=410, h=76, icon="doc", color="navy",
           explain="Extra knowledge that SKILL.md points to. Claude reads these files only when it reaches the step that needs them.")
    d.node(500, 340, "scripts/ticket_stats.py", "counts, SLA breaches, escalations", w=410, h=76, icon="gear", color="navy",
           explain="Code shipped with the skill. Claude runs it in the container instead of counting by hand, so the numbers are exact and repeatable.")

    # 1 question, 2 tool round trip, 3 read SKILL.md, 4 read references / run script, 5 report
    d.raw(f'<line x1="104" y1="180" x2="170" y2="180" stroke="{C["navy"]}" stroke-width="1.6" marker-end="url(#arrow)"/>')
    d.badge(137, 166, "1")
    d.raw(f'<line x1="170" y1="212" x2="104" y2="212" stroke="{C["green"]}" stroke-width="1.6" stroke-dasharray="5 4" marker-end="url(#arrowG)"/>')
    d.badge(137, 226, "5")
    label(d, 137, 200, "report", "middle", "navy")
    path_arrow(d, [(146, 382), (170, 382)], data=True)
    path_arrow(d, [(275, 234), (275, 340)])
    path_arrow(d, [(315, 340), (315, 234)], data=True)
    d.badge(295, 287, "2")
    label(d, 263, 280, "tool_use", "end", "navy")
    label(d, 327, 280, "tickets JSON", "start")
    d.raw(f'<line x1="420" y1="170" x2="500" y2="186" stroke="{C["navy"]}" stroke-width="1.6" marker-end="url(#arrow)"/>')
    d.badge(456, 158, "3")
    d.raw(f'<line x1="420" y1="200" x2="500" y2="282" stroke="{C["navy"]}" stroke-width="1.6" marker-end="url(#arrow)"/>')
    d.raw(f'<line x1="420" y1="222" x2="500" y2="378" stroke="{C["navy"]}" stroke-width="1.6" marker-end="url(#arrow)"/>')
    d.badge(452, 266, "4")

    d.note(
        28, 458, 440, 70,
        "Level 1: name + description, always in context. Level 2: SKILL.md, read when the task "
        "matches. Level 3: reference files and scripts, opened only when a step needs them.",
        tint="cream", label="Progressive disclosure",
        explain="This is why you can give Claude many skills without filling its context window.",
    )
    d.note(
        488, 458, 444, 70,
        "Tool: fetches data, runs in your code, every time it is called. Skill: your policy, "
        "template and scripts, uploaded once, used inside the container when relevant.",
        tint="white", label="Tool vs skill",
        explain="Use a tool to give Claude access to something. Use a skill to teach Claude how your team does something.",
    )
    _ = user, claude, code
    return ROOT / "src/lab-03-agent-skills/diagrams/skill-flow.svg", d


def bar(d: Diagram, x: float, y: float, w: float, h: float, text: str, fill: str, text_color: str = "white",
        outline: bool = False, explain: str = "") -> None:
    """A labelled rounded block, used to draw what is inside a request."""
    style = f'fill="#FFFFFF" stroke="{C[fill]}" stroke-width="1.4"' if outline else f'fill="{C[fill]}"'
    inner = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" {style}/>'
    inner += d._txt(x + w / 2, y + h / 2 + 4, text, 11, text_color, "700", "middle")
    d.raw(d._g(text, explain, inner) if explain else inner)


def context_patterns() -> tuple[Path, Diagram]:
    d = Diagram(960, 540, title="Four patterns for managing context", eyebrow="Lab 04")
    d.raw(d._txt(28, 84, "Keep each request small, pay less for what repeats, survive long sessions, and remember across sessions.", 13, "slate"))
    small = lambda x, y, s: d.raw(d._txt(x, y, s, 11, "slate", "400"))  # noqa: E731
    down = lambda x, y1, y2: d.raw(  # noqa: E731
        f'<line x1="{x}" y1="{y1}" x2="{x}" y2="{y2}" stroke="{C["green"]}" stroke-width="1.6" stroke-dasharray="5 4" marker-end="url(#arrowG)"/>')

    # 1. Just in time (steps 1-2)
    x = 28
    group_box(d, x, 104, 208, 336, "Just in time")
    small(x + 16, 146, "design pattern · steps 1-2")
    bar(d, x + 16, 160, 176, 34, "rules + SLA policy", "navy",
        explain="Only what every answer needs goes in the system prompt.")
    bar(d, x + 16, 200, 176, 28, "question", "green")
    small(x + 16, 252, "pulled in by tools, when asked:")
    for i, name in enumerate(["ticket list (summaries)", "one ticket thread", "one help article"]):
        bar(d, x + 16, 264 + i * 36, 176, 28, name, "teal", "navy", outline=True,
            explain="Loaded through a tool call only when the task needs it, instead of up front.")
    small(x + 16, 408, "step 1 loads all of it:")
    small(x + 16, 424, "70,000+ tokens per call")

    # 2. Prompt caching (step 3)
    x = 260
    group_box(d, x, 104, 208, 336, "Prompt caching")
    small(x + 16, 146, "API feature · step 3")
    bar(d, x + 16, 160, 176, 28, "tools", "green")
    bar(d, x + 16, 194, 176, 42, "system + help center", "green",
        explain="The stable prefix. Identical bytes on every call, so it is written to the cache once and read after that.")
    d.raw(f'<line x1="{x + 10}" y1="260" x2="{x + 198}" y2="260" stroke="{C["navy"]}" stroke-width="1.6" stroke-dasharray="3 3"/>')
    label(d, x + 104, 254, "cache_control", "middle", "navy")
    bar(d, x + 16, 270, 176, 40, "messages (change)", "navy",
        explain="Everything after the breakpoint is processed at the normal price on every call.")
    small(x + 16, 340, "call 1: write at 1.25x")
    small(x + 16, 358, "calls 2+: read at 0.05x")
    small(x + 16, 376, "prefix match: put what varies last")
    small(x + 16, 394, "lives 5 min, each hit renews it")

    # 3. Compaction (step 4)
    x = 492
    group_box(d, x, 104, 208, 336, "Compaction")
    small(x + 16, 146, "API feature (beta) · step 4")
    small(x + 34, 168, "before")
    small(x + 132, 168, "after")
    for i in range(6):
        bar(d, x + 16, 178 + i * 22, 80, 18, f"turn {i + 1}", "navy")
    bar(d, x + 112, 178, 80, 62, "summary", "green",
        explain="The compaction block. The API writes it when the input passes the trigger and ignores everything before it on later requests.")
    bar(d, x + 112, 246, 80, 18, "turn 5", "navy")
    bar(d, x + 112, 268, 80, 18, "turn 6", "navy")
    d.raw(f'<line x1="{x + 98}" y1="230" x2="{x + 110}" y2="230" stroke="{C["navy"]}" stroke-width="1.6" marker-end="url(#arrow)"/>')
    small(x + 16, 340, "trigger: 50,000+ input tokens")
    small(x + 16, 358, "append response.content")
    small(x + 16, 376, "older turns live on only")
    small(x + 16, 394, "in the summary")

    # 4. Memory tool (step 5)
    x = 724
    group_box(d, x, 104, 208, 336, "Memory tool")
    small(x + 16, 146, "API feature · step 5")
    bar(d, x + 16, 160, 176, 30, "session 1", "navy")
    down(x + 104, 192, 222)
    d.database(x + 49, 226, "/memories", w=110, h=64,
               explain="Files Claude views and edits through the memory tool. You implement the storage: files, a database, an encrypted store.")
    down(x + 104, 292, 318)
    bar(d, x + 16, 322, 176, 30, "session 2 (new chat)", "navy")
    small(x + 16, 376, "your code stores the files")
    small(x + 16, 394, "Claude checks them first")

    d.note(
        28, 458, 440, 70,
        "Use them together: just in time keeps each request small, caching makes the stable part "
        "cheap, compaction keeps a long session going, memory carries what matters to the next one.",
        tint="cream", label="Together",
        explain="The four patterns solve different problems, so production agents usually combine them.",
    )
    d.note(
        488, 458, 444, 70,
        "Same support desk as Lab 03: the tickets and get_recent_tickets, plus long ticket "
        "threads and a help center, so every pattern has real context to manage.",
        tint="white", label="The data",
        explain="The ticket threads (about 5,000 tokens each) are what make loading everything expensive.",
    )
    return ROOT / "src/lab-04-context-management/diagrams/context-patterns.svg", d


def lab_anatomy() -> tuple[Path, Diagram]:
    d = Diagram(960, 480, title="How a lab is organised", eyebrow="src/lab-NN-name/")

    group_box(d, 28, 88, 320, 350, "Shared by every language")
    d.node(48, 130, "prompts/Exc_NN.md", "system prompts & questions", w=280, h=76, icon="doc", color="green",
           explain="One Markdown file per exercise, with a ## section per prompt. Edit prompts here, with no code change.")
    d.node(48, 230, "prompts/tools.json", "tool definitions Claude sees", w=280, h=76, icon="api", color="green",
           explain="Tool names, descriptions and JSON schemas, used by labs that give Claude tools.")
    d.node(48, 330, "data/*.json", "fake data the tools return", w=280, h=76, icon="db", color="green",
           explain="Hardcoded data standing in for real APIs or databases, so every language behaves the same.")

    py = d.node(430, 140, "python/", "uv project · 01_*.py steps", w=230, icon="server", color="navy",
                explain="Run with uv run 01_....py. prompts.py and tools.py load the shared files.")
    ts = d.node(430, 300, "typescript/", "npm project · npm run stepN", w=230, icon="server", color="navy",
                explain="Run with npm run step1, step2, and so on. src/prompts.ts and src/tools.ts load the shared files.")
    api = d.node(740, 220, "Claude API", "Messages API", w=190, icon="llm", color="green",
                 explain="Both languages send the same prompts and tools, so they should behave the same.")

    path_arrow(d, [(348, 182), (430, 182)], data=True)
    path_arrow(d, [(348, 342), (430, 342)], data=True)
    label(d, 389, 266, "same text,", "middle")
    label(d, 389, 280, "same tools", "middle")
    d.arrow(py, api)
    d.arrow(ts, api)

    d.raw(d._txt(28, 458, "Also in each lab: README.md (objectives, steps, exercises).  Shared by all labs: the repo-root .env (credentials, CLAUDE_MODEL).",
                 11.5, "slate", "400"))
    return ROOT / "docs/diagrams/lab-anatomy.svg", d


# ---------------------------------------------------------------------------------- build
def finalize(d: Diagram, title: str) -> str:
    """Give the SVG an intrinsic size (so Markdown viewers don't shrink it) and a <title>."""
    svg = d.render()
    svg = svg.replace(
        "<svg viewBox", f'<svg width="{d.w}" height="{d.h}" role="img" aria-label="{title}" viewBox', 1
    )
    return svg.replace("<defs>", f"<title>{title}</title><defs>", 1)


def main() -> None:
    for build in (agent_loop, skill_flow, context_patterns, lab_anatomy):
        out, d = build()
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(finalize(d, d.title) + "\n", encoding="utf-8")
        print(f"wrote {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
