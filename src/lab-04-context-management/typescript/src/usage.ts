/**
 * Token and cost accounting, so every step can show what its context costs.
 *
 * Prices are list prices in US dollars per million tokens, for the models in PRICES_PER_MTOK.
 * For any other model the token counts are still shown, but the cost is reported as unknown.
 * Check https://platform.claude.com/docs/en/about-claude/pricing before you rely on a figure.
 */

export interface Prices {
  input: number; // uncached input
  cache_write: number; // writing the 5-minute cache: 1.25x input
  cache_read: number; // reading from the cache
  output: number;
}

export const PRICES_PER_MTOK: Record<string, Prices> = {
  "claude-opus-5-5": { input: 4.0, cache_write: 5.0, cache_read: 0.2, output: 20.0 }, // cache read 0.05x
  "claude-sonnet-5-5": { input: 2.0, cache_write: 2.5, cache_read: 0.1, output: 10.0 }, // cache read 0.05x
  "claude-haiku-5-5": { input: 0.1, cache_write: 0.125, cache_read: 0.01, output: 0.5 }, // cache read 0.1x
};

/** Haiku 5.5 has a second rate card for prompts longer than 100,000 tokens (cached tokens count). */
export const LONG_PROMPT_PRICES: Record<string, [number, Prices]> = {
  "claude-haiku-5-5": [100_000, { input: 0.5, cache_write: 0.625, cache_read: 0.05, output: 2.5 }],
};

/** The prices for one call of `model` with a prompt of `promptTokens`, or undefined if unknown. */
export function pricesFor(model: string, promptTokens = 0): Prices | undefined {
  const long = LONG_PROMPT_PRICES[model];
  if (long && promptTokens > long[0]) return long[1];
  return PRICES_PER_MTOK[model];
}

export interface CallUsage {
  input: number;
  cache_write: number;
  cache_read: number;
  output: number;
}

interface ApiUsage {
  input_tokens: number;
  output_tokens: number;
  cache_creation_input_tokens?: number | null;
  cache_read_input_tokens?: number | null;
}

/** Running totals across one or more API calls to `model`. */
export class Usage implements CallUsage {
  input = 0;
  cache_write = 0;
  cache_read = 0;
  output = 0;
  calls = 0;
  perCall: CallUsage[] = [];
  private totalCost: number | undefined = 0;
  private totalCostWithoutCache: number | undefined = 0;

  constructor(readonly model: string) {}

  /** Add a response's `usage`. Returns this call's numbers. */
  add(usage: ApiUsage): CallUsage {
    const call = {
      input: usage.input_tokens,
      cache_write: usage.cache_creation_input_tokens ?? 0,
      cache_read: usage.cache_read_input_tokens ?? 0,
      output: usage.output_tokens,
    };
    this.input += call.input;
    this.cache_write += call.cache_write;
    this.cache_read += call.cache_read;
    this.output += call.output;
    this.calls += 1;
    this.perCall.push(call);

    const prompt = call.input + call.cache_write + call.cache_read;
    const p = pricesFor(this.model, prompt);
    if (p === undefined || this.totalCost === undefined || this.totalCostWithoutCache === undefined) {
      this.totalCost = this.totalCostWithoutCache = undefined;
    } else {
      this.totalCost +=
        (call.input * p.input + call.cache_write * p.cache_write + call.cache_read * p.cache_read + call.output * p.output) / 1e6;
      this.totalCostWithoutCache += (prompt * p.input + call.output * p.output) / 1e6;
    }
    return call;
  }

  /** Total input tokens sent, cached or not. */
  get context(): number {
    return this.input + this.cache_write + this.cache_read;
  }

  /** The cost in US dollars, or undefined if the model's prices are not in PRICES_PER_MTOK. */
  cost(): number | undefined {
    return this.totalCost;
  }

  /** What the same calls would cost if nothing were cached. */
  costWithoutCache(): number | undefined {
    return this.totalCostWithoutCache;
  }

  summary(): string {
    const n = (x: number) => x.toLocaleString("en-US");
    const cost = this.cost();
    const price = cost === undefined ? `No price known for ${this.model}` : `Cost about $${cost.toFixed(4)} on ${this.model}`;
    return (
      `${this.calls} call(s): ${n(this.context)} input tokens (${n(this.input)} uncached, ${n(this.cache_write)} cache write, ` +
      `${n(this.cache_read)} cache read), ${n(this.output)} output tokens. ${price}`
    );
  }
}
