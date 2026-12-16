/**
 * The lab's tool: its definition (shared with Python) and its implementation.
 *
 * The tool *definition* lives in ../prompts/tools.json. It is what Claude sees.
 * The tool *implementation* lives here. It is what your code runs when Claude asks for the tool.
 * The tickets are fake (../data/tickets.json). In a real app this would call your helpdesk's
 * API (Zendesk, Freshdesk, Jira Service Management, ...).
 */
import Anthropic from "@anthropic-ai/sdk";
import { readFileSync } from "node:fs";

const readJson = (relative: string): unknown =>
  JSON.parse(readFileSync(new URL(`../../${relative}`, import.meta.url), "utf8"));

interface Ticket {
  id: string;
  updated_at: string;
  [field: string]: unknown;
}
const DATA = readJson("data/tickets.json") as { as_of: string; tickets: Ticket[] };

/** Return the tool definitions from tools.json: all of them, or only the ones named. */
export function loadTools(...names: string[]): Anthropic.Tool[] {
  const tools = readJson("prompts/tools.json") as Anthropic.Tool[];
  return tools.filter((t) => names.length === 0 || names.includes(t.name));
}

/** Tickets created or updated in the last `days` days, newest update first, as JSON. */
export function getRecentTickets({ days }: { days: number }): string {
  if (!(days >= 1 && days <= 30)) throw new Error(`days must be between 1 and 30, got ${days}.`);
  const since = Date.parse(DATA.as_of) - days * 24 * 3600 * 1000;
  const tickets = DATA.tickets
    .filter((t) => Date.parse(t.updated_at) >= since)
    .sort((a, b) => b.updated_at.localeCompare(a.updated_at));
  return JSON.stringify({ as_of: DATA.as_of, days, count: tickets.length, tickets });
}

// Each function takes the tool's input object. Claude's input matches the schema because the
// tool is `strict`, so it is passed through as-is.
export const TOOL_FUNCTIONS: Record<string, (input: any) => string> = {
  get_recent_tickets: getRecentTickets,
};

/** Run the tool Claude asked for. Throws for unknown tools or bad input. */
export function runTool(name: string, input: unknown): string {
  const fn = TOOL_FUNCTIONS[name];
  if (!fn) throw new Error(`Unknown tool: ${name}`);
  return fn(input);
}
