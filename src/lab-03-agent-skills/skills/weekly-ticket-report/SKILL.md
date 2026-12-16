---
name: weekly-ticket-report
description: Writes the weekly customer support status report from a list of support tickets, with SLA breaches, escalations and trends. Use when asked for a weekly ticket report, a support status summary, SLA breaches, or the state of the support queue.
---

# Weekly ticket report

Use this skill to turn a week of support tickets into the support team's standard status
report. Follow these steps in order.

## 1. Get the tickets

Call the `get_recent_tickets` tool with `days=7`, unless the user asked for another period.
Keep its JSON output exactly as returned.

## 2. Compute the numbers with the script

Do not count tickets or compute times by hand. Save the JSON from step 1 to `tickets.json` in
the working directory, then run the script that ships with this skill:

```bash
python <this skill's folder>/scripts/ticket_stats.py tickets.json
```

It prints JSON with every number the report needs: counts, SLA breaches (already checked
against the policy), escalation candidates, possible incidents and aging tickets. Use its
numbers as they are.

## 3. Apply the policy

Read `reference/sla_policy.md` in this skill's folder. It defines the SLA targets, what counts
as a breach, and when to escalate. The script applies the targets; use the policy to explain
breaches and to choose the owner of each escalation.

## 4. Write the report

Read `reference/report_template.md` and follow it exactly: same sections, same order, same
tables. Return the report as your answer (Markdown), not as a file.

## Rules

- Always cite ticket IDs (for example `SUP-1041`) so the team can open them.
- Name customers by company only. Never include people's names, emails or phone numbers from
  ticket text. Assignee first names with an initial are fine.
- Be factual. If the data doesn't show a cause, say "cause unknown" rather than guessing.
