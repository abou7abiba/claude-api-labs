"""Generate the long, fake conversation thread of every ticket in tickets.json.

Run:  uv run --no-project python generate_threads.py      (from this folder)

Each thread is about 5,000 tokens: the customer's messages, the agent's replies, internal
notes and a pasted log excerpt. That is realistic (customers paste logs) and it is what makes
context management matter: loading every thread up front costs ~100,000 tokens, and a triage
session that reads a dozen threads passes the 50,000-token compaction trigger.

The output is deterministic (fixed seed per ticket). A few key facts per ticket are hidden in
the noise; the agent has to find them.
"""

import json
import random
from datetime import datetime, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "threads"
LOG_LINES = 170

# What the customer says, and the internal note with the key fact, per ticket.
FACTS: dict[str, tuple[str, str]] = {
    "SUP-1030": ("Please replace the logo on our invoices with the attached one.", "Logo updated by Billing. Customer confirmed."),
    "SUP-1033": ("Scheduled reports arrive with times in UTC instead of our local time.", "Fixed in 4.1.3: report timezone now follows the workspace setting."),
    "SUP-1036": ("We want to move from Pro to Enterprise for SSO.", "Upgrade done by the account manager. SSO enabled."),
    "SUP-1038": ("Our bulk import of 48,000 customer records always stops at row 10,000.", "Customer is on Enterprise and asked for an assisted import twice. Account manager not yet informed. Customer threatens to escalate to their CIO."),
    "SUP-1041": ("Since your 4.2 update on Tuesday, nobody at Northwind can log in with SSO. 300 users are locked out.", "Matches INC-311 (old /sso/acs path). Customer's IdP still posts to /sso/acs. Their admin has no password login, so the KB-103 workaround needs the ACS URL change. Customer's renewal is due on 31 December."),
    "SUP-1042": ("Okta keeps redirecting between your login page and Okta. It started on 9 December.", "Same root cause as SUP-1041 (INC-311). Customer uses a custom domain, so the ACS path change in KB-102 applies."),
    "SUP-1043": ("Password reset emails never arrive for our users.", "Mail logs show delivery to fabrikam.com was rejected by their spam filter. Waiting for the customer's IT team to allow-list no-reply@acme.cloud."),
    "SUP-1044": ("Every two-factor code is rejected, for all three of our admins.", "All three admins are locked out at once, which suggests a 2FA reset is needed rather than clock drift. Phone call from the CEO, upset."),
    "SUP-1045": ("Our December invoice has 19% VAT but we are in a 21% country.", "Billing address was out of date. Invoice reissued as INV-2041-R1."),
    "SUP-1046": ("We were charged twice for December.", "Both charges settled. Refund REF-7781 issued on 8 December."),
    "SUP-1047": ("We have 12 unused seats and want a refund.", "Renewal was 3 November, so the 30-day refund window closed on 3 December. Offer a credit on the next invoice per KB-203. Customer not told yet."),
    "SUP-1048": ("CSV export of the yearly sales report times out every time.", "Customer uses the old Quick export button. KB-301 fix not yet sent. Wide World also has SUP-1038 open: same account, two stuck tickets."),
    "SUP-1049": ("Dashboard charts are blank in Safari.", "Customer is on Safari 15.6 (macOS Monterey). KB-303 applies: needs 16.4+."),
    "SUP-1050": ("The /orders endpoint returns HTTP 500 since this morning.", "Caused by a bad deploy, rolled back at 13:30. Postmortem PM-52 linked."),
    "SUP-1051": ("How do I add another admin?", "Sent KB-501. Customer on Free plan, which allows one admin; they upgraded to Pro."),
    "SUP-1052": ("Please add dark mode.", "Logged as a vote on IDEA-88 and sent the link."),
    "SUP-1053": ("Your webhooks no longer include customer_id, our integration broke.", "Schema version 2 since 4.1 (KB-401). Customer can pin version 1. Nobody has replied yet."),
    "SUP-1054": ("The Slack integration stopped posting our alerts yesterday.", "Slack app token was revoked on 9 December by the customer's Slack admin. Reconnect per KB-402."),
    "SUP-1055": ("Please change our billing contact to finance@fourthcoffee.example.", "Changed on the request of a verified admin."),
    "SUP-1056": ("What is your data retention period after cancellation? Our auditors need it in writing.", "Sent KB-502. Customer asked for a signed DPA: forwarded to legal@acme.cloud, waiting for Legal."),
    "SUP-1057": ("I can't log in to the mobile app, it says 'Unsupported login method'.", "App version 3.6 in the screenshot. KB-106 applies: needs 3.8+."),
}

LEVELS = ["INFO", "INFO", "INFO", "DEBUG", "WARN", "ERROR"]
COMPONENTS = ["auth", "session", "api-gw", "web", "billing", "export", "worker", "integrations", "cdn"]
MESSAGES = ["request completed status=200", "cache miss key=tenant-config", "token refreshed",
            "retrying upstream call attempt=2", "slow query took=1840ms", "user agent parsed",
            "redirect issued location=/login", "rate limit check passed", "feature flag evaluated",
            "websocket reconnect", "upstream timeout after 30000ms", "csrf token validated",
            "session cookie set secure=true", "background job queued", "response compressed gzip"]


def log_excerpt(rng: random.Random, start: datetime) -> list[str]:
    lines, t = [], start
    for _ in range(LOG_LINES):
        t += timedelta(seconds=rng.randint(1, 40))
        lines.append(f"{t.isoformat()}Z {rng.choice(LEVELS):5} [{rng.choice(COMPONENTS)}] "
                     f"req={rng.getrandbits(48):012x} {rng.choice(MESSAGES)}")
    return lines


def build_thread(ticket: dict) -> str:
    rng = random.Random(ticket["id"])  # fixed seed: same output every run
    ask, note = FACTS[ticket["id"]]
    created = datetime.fromisoformat(ticket["created_at"].replace("Z", ""))
    out = [f"# {ticket['id']}: {ticket['subject']}", "",
           f"Customer: {ticket['customer']} ({ticket['plan']}) | Priority: {ticket['priority']} | "
           f"Status: {ticket['status']} | Assignee: {ticket['assignee'] or 'unassigned'}", "",
           f"## {ticket['created_at']} - Customer", "", f"Hi team, {ask}", "",
           "Thanks,", f"{ticket['customer']} IT", "",
           f"## {ticket['created_at']} - Automatic reply", "",
           "Thanks for contacting Acme Cloud Support. We have received your request and will reply soon.", ""]
    if ticket["first_response_at"]:
        out += [f"## {ticket['first_response_at']} - Agent ({ticket['assignee']})", "",
                "Thanks for reaching out. Could you send us the logs from the time it happened, so we can investigate?", ""]
    out += [f"## {(created + timedelta(hours=3)).isoformat()}Z - Customer", "",
            "Here is what our proxy logged when it happened:", "", "```"]
    out += log_excerpt(rng, created)
    out += ["```", "", f"## {(created + timedelta(hours=4)).isoformat()}Z - Internal note", "", note, ""]
    if ticket["resolved_at"]:
        out += [f"## {ticket['resolved_at']} - Agent ({ticket['assignee']})", "",
                "This is now resolved on our side. Please reply if anything still looks wrong.", ""]
    return "\n".join(out)


def main() -> None:
    OUT.mkdir(exist_ok=True)
    tickets = json.loads((HERE / "tickets.json").read_text(encoding="utf-8"))["tickets"]
    total = 0
    for ticket in tickets:
        text = build_thread(ticket)
        (OUT / f"{ticket['id']}.md").write_text(text, encoding="utf-8", newline="\n")
        total += len(text)
    print(f"wrote {len(tickets)} threads to threads/  ({total:,} characters, about {total // 4:,} tokens)")


if __name__ == "__main__":
    main()
