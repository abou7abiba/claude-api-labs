# Support SLA policy

All times are calendar hours, measured from the ticket's `created_at`.

## Targets

| Priority | First response within | Resolution within |
|----------|-----------------------|-------------------|
| urgent   | 1 hour                | 24 hours          |
| high     | 4 hours               | 48 hours          |
| normal   | 8 hours               | 120 hours (5 days) |
| low      | 24 hours              | 240 hours (10 days) |

## What counts as a breach

- **First response breach:** the first response came after the target, or there is still no
  response and the target time has passed.
- **Resolution breach:** the ticket was resolved after the target, or it is still `new` or
  `open` and the target time has passed.
- Tickets in `pending` status are waiting on the customer. They are not counted as resolution
  breaches while pending.

## Escalation rules

Escalate a ticket to the support lead when any of these is true:

1. An `urgent` ticket is not resolved.
2. An `enterprise` customer's ticket has breached any SLA.
3. A ticket has been open for more than 7 days (aging).

Flag a **possible incident** to the engineering on-call when 3 or more tickets in the same
category were created within 48 hours of each other.

## Owners

| Escalation | Owner |
|------------|-------|
| Urgent or enterprise tickets | Support lead (Amira S.) |
| Possible incident | Engineering on-call |
| Billing disputes | Finance operations |
| Aging tickets | The ticket's assignee, with the support lead in copy |
