/**
 * The lab's tools and support data, shared with Python through ../prompts and ../data.
 *
 * Tool *definitions* live in ../prompts/tools.json. They are what Claude sees.
 * Tool *implementations* live here. They are what your code runs when Claude asks for a tool.
 * get_recent_tickets is the same tool as in Lab 03. The data is fake: tickets.json (from
 * Lab 03), threads/*.md (long conversations, from generate_threads.py), help_center.json and
 * sla_policy.md.
 */
import Anthropic from "@anthropic-ai/sdk";
import { existsSync, readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";

export const LAB_DIR = fileURLToPath(new URL("../../", import.meta.url));
const read = (relative: string): string => readFileSync(new URL(`../../${relative}`, import.meta.url), "utf8");

interface Ticket {
  id: string;
  status: string;
  updated_at: string;
  [field: string]: unknown;
}
interface Article {
  id: string;
  title: string;
  keywords: string[];
  text: string;
}
const TICKETS = JSON.parse(read("data/tickets.json")) as { as_of: string; tickets: Ticket[] };
const HELP = (JSON.parse(read("data/help_center.json")) as { articles: Article[] }).articles;

/** Return the tool definitions from tools.json: all of them, or only the ones named. */
export function loadTools(...names: string[]): Anthropic.Tool[] {
  const tools = JSON.parse(read("prompts/tools.json")) as Anthropic.Tool[];
  return tools.filter((t) => names.length === 0 || names.includes(t.name));
}

// ---------------------------------------------------------------------------------- tools
/** Tickets created or updated in the last `days` days, newest update first, as JSON. */
export function getRecentTickets({ days }: { days: number }): string {
  if (!(days >= 1 && days <= 30)) throw new Error(`days must be between 1 and 30, got ${days}.`);
  const since = Date.parse(TICKETS.as_of) - days * 24 * 3600 * 1000;
  const tickets = TICKETS.tickets
    .filter((t) => Date.parse(t.updated_at) >= since)
    .sort((a, b) => b.updated_at.localeCompare(a.updated_at));
  return JSON.stringify({ as_of: TICKETS.as_of, days, count: tickets.length, tickets });
}

/** The full conversation of one ticket (long: about 5,000 tokens). */
export function getTicketThread({ ticket_id }: { ticket_id: string }): string {
  const relative = `data/threads/${ticket_id.trim().toUpperCase()}.md`;
  if (!/^[A-Z0-9-]+$/.test(ticket_id.trim().toUpperCase()) || !existsSync(new URL(`../../${relative}`, import.meta.url))) {
    throw new Error(`No ticket ${ticket_id}.`);
  }
  return read(relative);
}

/** Up to 3 matching help articles (id and title), best match first, as JSON. */
export function searchHelpCenter({ query }: { query: string }): string {
  const terms = query.toLowerCase().match(/[a-z0-9.]+/g) ?? [];
  const score = (a: Article): number => {
    const [title, keywords, text] = [a.title.toLowerCase(), a.keywords.join(" "), a.text.toLowerCase()];
    return terms.reduce(
      (sum, t) => sum + 3 * Number(title.includes(t)) + 2 * Number(keywords.includes(t)) + Number(text.includes(t)),
      0,
    );
  };
  const matches = HELP.map((a) => ({ s: score(a), id: a.id, title: a.title }))
    .filter((r) => r.s > 0)
    .sort((a, b) => b.s - a.s || a.id.localeCompare(b.id))
    .slice(0, 3)
    .map(({ id, title }) => ({ id, title }));
  return matches.length ? JSON.stringify(matches) : `No help articles match "${query}".`;
}

/** The full text of one help article. */
export function getHelpArticle({ article_id }: { article_id: string }): string {
  const article = HELP.find((a) => a.id === article_id.trim().toUpperCase());
  if (!article) throw new Error(`No help article ${article_id}.`);
  return `${article.id}: ${article.title}\n\n${article.text}`;
}

// Each function takes the tool's input object. Claude's input matches the schema because the
// tools are `strict`, so it is passed through as-is.
export const TOOL_FUNCTIONS: Record<string, (input: any) => string> = {
  get_recent_tickets: getRecentTickets,
  get_ticket_thread: getTicketThread,
  search_help_center: searchHelpCenter,
  get_help_article: getHelpArticle,
};

/** Run the tool Claude asked for. Throws for unknown tools or bad input. */
export function runTool(name: string, input: unknown): string {
  const fn = TOOL_FUNCTIONS[name];
  if (!fn) throw new Error(`Unknown tool: ${name}`);
  return fn(input);
}

// ------------------------------------------------------------- documents for the system prompt
export const slaPolicy = (): string => read("data/sla_policy.md").trim();

/** Every help article, as one Markdown document. */
export const helpCenter = (): string => HELP.map((a) => `## ${a.id}: ${a.title}\n${a.text}`).join("\n\n");

/** One ticket's summary (no conversation), as JSON. */
export function ticketSummary(ticketId: string): string {
  const ticket = TICKETS.tickets.find((t) => t.id === ticketId);
  if (!ticket) throw new Error(`No ticket ${ticketId}.`);
  return JSON.stringify(ticket);
}

/** The ids of this week's tickets that are not resolved or closed, oldest first. */
export function openTicketIds(days = 7): string[] {
  const { tickets } = JSON.parse(getRecentTickets({ days })) as { tickets: Ticket[] };
  return tickets.filter((t) => !["resolved", "closed"].includes(t.status)).map((t) => t.id).sort();
}

/** All the support data at once: the 'load everything up front' approach of step 1. */
export function everything(days = 7): string {
  const { tickets } = JSON.parse(getRecentTickets({ days })) as { tickets: Ticket[] };
  const threads = tickets.map((t) => getTicketThread({ ticket_id: t.id })).join("\n\n");
  return (
    `<sla_policy>\n${slaPolicy()}\n</sla_policy>\n\n<help_center>\n${helpCenter()}\n</help_center>\n\n` +
    `<tickets>\n${JSON.stringify(tickets)}\n</tickets>\n\n<ticket_threads>\n${threads}\n</ticket_threads>`
  );
}
