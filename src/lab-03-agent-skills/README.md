# Lab 03: Agent Skills for a support desk

> A tool gives Claude access to something. A skill teaches Claude how your team does something.

In Lab 02 you gave Claude tools. Tools bring data, but not know-how: Claude can fetch this
week's support tickets, yet it doesn't know your SLA targets, when to escalate, or what your
weekly report looks like. In this lab you package that know-how as an **Agent Skill**: a
folder with instructions, reference files and a script. You upload it once, and Claude loads
it only when a request needs it.

The business case: a customer support team wants the same weekly ticket status report every
Friday, with SLA breaches, escalations and trends, computed the same way every time.

## Objectives

By the end of this lab you can:

1. Write a skill: a folder with a `SKILL.md` (frontmatter + instructions) and supporting files.
2. Upload a skill, and new versions of it, with the **Skills API**.
3. Load a custom skill in a request with `container.skills` and the code execution tool.
4. Combine your own tool (the ticket data) with a skill (the know-how) in one agent loop.
5. Explain **progressive disclosure**, and when to use a skill instead of a longer prompt.

## Key concepts

| Concept | One-line explanation |
|---------|----------------------|
| Skill | A folder with a `SKILL.md` at its root, plus any files it needs (docs, templates, scripts). |
| Frontmatter | The `name` and `description` at the top of `SKILL.md`. Claude always sees these. |
| Progressive disclosure | Claude reads `SKILL.md`, then its other files, only when the task calls for them. |
| Skills API | `client.skills.create(...)` uploads a skill; `client.skills.versions.create(...)` updates it. |
| `container.skills` | The skills available in a request: `[{"type": "custom", "skill_id": ..., "version": "latest"}]`. |
| Code execution tool | `code_execution_20260521`: the sandbox where skill files live and scripts run. Required for skills. |
| Container id | The sandbox is kept across turns only if you send back the `container.id` you received. |
| `pause_turn` | The server paused a long turn. Send the conversation back unchanged to continue. |

## How a skill is used

![How Claude loads and uses a skill: the support lead asks for the report; Claude calls get_recent_tickets, which your code runs; Claude reads SKILL.md in the code execution container, then the SLA policy and report template, runs the stats script, and returns the report.](diagrams/skill-flow.svg)

## The skill

```text
skills/weekly-ticket-report/
├── SKILL.md                     name + description, then the 4 steps to follow
├── reference/
│   ├── sla_policy.md            SLA targets, what counts as a breach, escalation rules, owners
│   └── report_template.md       the exact report layout
└── scripts/
    └── ticket_stats.py          computes counts, SLA breaches, escalations, possible incidents
```

The script is plain Python with no dependencies, so it runs in Claude's container. You can
also run it yourself to see what Claude will get:

```bash
cd python
uv run python -c "from tools import get_recent_tickets; print(get_recent_tickets(7))" > tickets.json
uv run python ../skills/weekly-ticket-report/scripts/ticket_stats.py tickets.json
```

## Setup

Set up credentials and, optionally, `CLAUDE_MODEL` and `CLAUDE_EFFORT` (see the root
[README](../../README.md)). Then install one or both languages:

```bash
cd python && uv sync          # Python
cd typescript && npm install  # TypeScript
```

Skills need the code execution tool. It is billed by container time on top of tokens; see
[pricing](https://platform.claude.com/docs/en/about-claude/pricing).

## Steps

| Step | What you learn | Python | TypeScript |
|------|----------------|--------|------------|
| 1 | Upload the skill folder with the Skills API (re-run to upload a new version) | `uv run 01_upload_skill.py` | `npm run step1` |
| 2 | Baseline: the ticket tool only, no skill. Claude has the data but not the know-how | `uv run 02_report_without_skill.py` | `npm run step2` |
| 3 | The same question with the skill: watch Claude open `SKILL.md`, run the script, follow the template | `uv run 03_report_with_skill.py` | `npm run step3` |
| 4 | Clean up: delete the skill and its versions | `uv run 04_delete_skill.py` | `npm run step4` |

Steps 2 and 3 use the same prompts and the same data, so any difference comes from the skill.
Read each file's header comment before you run it: it lists what to watch for.

### Where things live

| What | Where | Shared by both languages? |
|------|-------|---------------------------|
| System prompts and questions | [`prompts/Exc_02.md`, `Exc_03.md`](prompts/) | Yes |
| Tool definition (what Claude sees) | [`prompts/tools.json`](prompts/tools.json) | Yes |
| Fake ticket data | [`data/tickets.json`](data/tickets.json) | Yes |
| The skill | [`skills/weekly-ticket-report/`](skills/weekly-ticket-report/) | Yes |
| Tool implementation | `python/tools.py`, `typescript/src/tools.ts` | No, one per language |
| Skill upload and lookup | `python/skill_helpers.py`, `typescript/src/skillHelpers.ts` | No, one per language |

The ticket data is fixed at `as_of` = 2026-12-11, so "this week" always means the same 18
tickets, whenever you run the lab. In a real app, `get_recent_tickets` would call your
helpdesk's API.

## Exercises

1. **Steps 2 and 3:** Run each one twice. Which report has the same sections and numbers
   both times? Which one finds the SLA breaches, and which one knows who to escalate to?
2. **Step 3:** Find the lines where Claude reads `SKILL.md`, `sla_policy.md` and
   `report_template.md`. Does it read them all? In what order, and why?
3. **Step 3:** Compare the `Tokens:` line with step 2. What does the skill cost, and where
   does the extra cost come from?
4. **Skill:** Change the urgent first-response target to 30 minutes in both `sla_policy.md`
   and `ticket_stats.py`. Re-run step 1 (new version), then step 3. No code changed. What
   does that tell you about who can own a skill?
5. **Skill:** Add a "Customer health" section to `report_template.md` that lists enterprise
   customers with more than one open ticket. Upload and re-run.
6. **Description:** Change the question in `Exc_03.md` to "Which tickets are breaching their
   SLA?". Does Claude still use the skill? Now change the skill's `description` so it doesn't
   mention SLA breaches, upload, and ask again.
7. **Negative test:** Ask "How do I reset a customer's password?" in `Exc_03.md`. Claude
   should not open the skill. Does it?
8. **Your own skill:** Write a second skill, for example `ticket-reply-drafter`, that drafts a
   reply to one ticket in your company's tone. Upload it and load both skills in step 3.

## Further reading

- [Agent Skills overview](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/overview)
- [Using skills with the API](https://platform.claude.com/docs/en/build-with-claude/skills-guide)
- [Code execution tool](https://platform.claude.com/docs/en/agents-and-tools/tool-use/code-execution-tool)
