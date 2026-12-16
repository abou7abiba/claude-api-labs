"""Compute the numbers for the weekly support report.

Usage:  python ticket_stats.py tickets.json

tickets.json is the JSON returned by the get_recent_tickets tool:
{"as_of": "...", "days": 7, "count": n, "tickets": [...]}

Prints JSON: counts, SLA breaches, escalation candidates, possible incidents and aging tickets.
The SLA targets below must match reference/sla_policy.md. Standard library only, because this
script runs inside Claude's code execution container.
"""

import json
import sys
from collections import Counter
from datetime import datetime, timedelta
from statistics import median

# Hours, per priority: (first response, resolution). Keep in sync with reference/sla_policy.md.
SLA_HOURS = {"urgent": (1, 24), "high": (4, 48), "normal": (8, 120), "low": (24, 240)}
CLOSED = {"resolved", "closed"}
AGING_HOURS = 7 * 24
INCIDENT_SIZE, INCIDENT_WINDOW_HOURS = 3, 48


def ts(value: str | None) -> datetime | None:
    return datetime.fromisoformat(value.replace("Z", "+00:00")) if value else None


def hours(delta: timedelta) -> float:
    return round(delta.total_seconds() / 3600, 1)


def main(path: str) -> None:
    data = json.load(open(path, encoding="utf-8"))
    as_of = ts(data["as_of"])
    assert as_of is not None
    start = as_of - timedelta(days=data.get("days", 7))
    tickets = data["tickets"]

    first_response_breaches, resolution_breaches, response_times = [], [], []
    escalations: dict[str, list[str]] = {}
    aging = []
    for t in tickets:
        created, responded, resolved = ts(t["created_at"]), ts(t["first_response_at"]), ts(t["resolved_at"])
        assert created is not None
        fr_target, res_target = SLA_HOURS[t["priority"]]
        is_open = t["status"] not in CLOSED
        ref = {"id": t["id"], "customer": t["customer"], "plan": t["plan"], "priority": t["priority"], "status": t["status"]}

        # First response
        if responded:
            response_times.append(hours(responded - created))
        waited = hours((responded or as_of) - created)
        if (responded or is_open) and waited > fr_target:
            first_response_breaches.append({**ref, "target_h": fr_target, "actual_h": waited, "over_h": round(waited - fr_target, 1), "responded": bool(responded)})

        # Resolution (pending tickets wait on the customer, so they don't breach)
        if resolved or t["status"] in {"new", "open"}:
            took = hours((resolved or as_of) - created)
            if took > res_target:
                resolution_breaches.append({**ref, "target_h": res_target, "actual_h": took, "over_h": round(took - res_target, 1), "resolved": bool(resolved)})

        # Aging and escalations
        age = hours(as_of - created)
        if is_open and age > AGING_HOURS:
            aging.append({**ref, "age_days": round(age / 24, 1), "assignee": t["assignee"]})
            escalations.setdefault(t["id"], []).append("open for more than 7 days")
        if t["priority"] == "urgent" and is_open:
            escalations.setdefault(t["id"], []).append("urgent ticket not resolved")

    breached_ids = {b["id"] for b in first_response_breaches + resolution_breaches}
    for t in tickets:
        if t["plan"] == "enterprise" and t["id"] in breached_ids:
            escalations.setdefault(t["id"], []).append("enterprise customer with an SLA breach")

    # Possible incidents: INCIDENT_SIZE+ tickets in one category created within the window.
    incidents = []
    for category in sorted({t["category"] for t in tickets}):
        in_cat = sorted((t for t in tickets if t["category"] == category), key=lambda t: t["created_at"])
        flagged: set[str] = set()
        for i, first in enumerate(in_cat):
            limit = ts(first["created_at"]) + timedelta(hours=INCIDENT_WINDOW_HOURS)  # type: ignore[operator]
            group = [t for t in in_cat[i:] if ts(t["created_at"]) <= limit]  # type: ignore[operator]
            if len(group) >= INCIDENT_SIZE:
                flagged.update(t["id"] for t in group)
        if flagged:
            incidents.append({"category": category, "tickets": sorted(flagged)})

    by_id = {t["id"]: t for t in tickets}
    result = {
        "period": {"start": start.date().isoformat(), "end": as_of.date().isoformat(), "as_of": data["as_of"]},
        "counts": {
            "active_this_week": len(tickets),
            "new_this_week": sum(ts(t["created_at"]) >= start for t in tickets),  # type: ignore[operator]
            "resolved_or_closed_this_week": sum(bool(t["resolved_at"]) and ts(t["resolved_at"]) >= start for t in tickets),  # type: ignore[operator]
            "open_backlog": sum(t["status"] not in CLOSED for t in tickets),
            "unassigned": sorted(t["id"] for t in tickets if t["assignee"] is None and t["status"] not in CLOSED),
            "by_status": dict(Counter(t["status"] for t in tickets)),
            "by_priority": dict(Counter(t["priority"] for t in tickets)),
            "by_category": dict(Counter(t["category"] for t in tickets).most_common()),
        },
        "median_first_response_h": round(median(response_times), 1) if response_times else None,
        "first_response_breaches": first_response_breaches,
        "resolution_breaches": resolution_breaches,
        "escalations": [
            {"id": i, "customer": by_id[i]["customer"], "plan": by_id[i]["plan"], "priority": by_id[i]["priority"], "reasons": r}
            for i, r in sorted(escalations.items())
        ],
        "possible_incidents": incidents,
        "aging": aging,
    }
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Usage: python ticket_stats.py tickets.json")
    main(sys.argv[1])
