<!-- The same question as step 1. Here only the SLA policy is appended to the system prompt;
     tickets, threads and help articles are loaded through tools, only when needed. -->

## System Prompt

You are a support agent assistant for the Acme Cloud customer support team.
Answer from the support data you have. Never invent ticket details, policies or help articles.
Keep the answer short: SLA status, likely cause, then a draft reply to the customer.
Load only what you need: open a ticket's thread or a help article only when the question needs it.

## Question

Look at ticket SUP-1044. Is it breaching its SLA, what is the most likely cause, and what should we reply to the customer?

## Model

claude-haiku-5-5

## Effort

low
