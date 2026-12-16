"""Token and cost accounting, so every step can show what its context costs.

Prices are list prices in US dollars per million tokens, for the models in PRICES_PER_MTOK.
For any other model the token counts are still shown, but the cost is reported as unknown.
Check https://platform.claude.com/docs/en/about-claude/pricing before you rely on a figure.
"""

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class Prices:
    input: float  # uncached input
    cache_write: float  # writing the 5-minute cache: 1.25x input
    cache_read: float  # reading from the cache
    output: float


PRICES_PER_MTOK: dict[str, Prices] = {
    "claude-opus-5-5": Prices(input=4.00, cache_write=5.00, cache_read=0.20, output=20.00),  # cache read 0.05x
    "claude-sonnet-5-5": Prices(input=2.00, cache_write=2.50, cache_read=0.10, output=10.00),  # cache read 0.05x
    "claude-haiku-5-5": Prices(input=0.10, cache_write=0.125, cache_read=0.01, output=0.50),  # cache read 0.1x
}

# Haiku 5.5 has a second rate card for prompts longer than 100,000 tokens (cached tokens count).
LONG_PROMPT_PRICES: dict[str, tuple[int, Prices]] = {
    "claude-haiku-5-5": (100_000, Prices(input=0.50, cache_write=0.625, cache_read=0.05, output=2.50)),
}


def prices_for(model: str, prompt_tokens: int = 0) -> Prices | None:
    """The prices for one call of `model` with a prompt of `prompt_tokens`, or None if unknown."""
    long = LONG_PROMPT_PRICES.get(model)
    if long and prompt_tokens > long[0]:
        return long[1]
    return PRICES_PER_MTOK.get(model)


@dataclass
class Usage:
    """Running totals across one or more API calls to `model`."""

    model: str
    input: int = 0
    cache_write: int = 0
    cache_read: int = 0
    output: int = 0
    calls: int = 0
    per_call: list[dict[str, int]] = field(default_factory=lambda: [])
    _cost: float | None = 0.0
    _cost_without_cache: float | None = 0.0

    def add(self, usage: Any) -> dict[str, int]:
        """Add a response's `usage`. Returns this call's numbers."""
        call = {
            "input": usage.input_tokens,
            "cache_write": usage.cache_creation_input_tokens or 0,
            "cache_read": usage.cache_read_input_tokens or 0,
            "output": usage.output_tokens,
        }
        self.input += call["input"]
        self.cache_write += call["cache_write"]
        self.cache_read += call["cache_read"]
        self.output += call["output"]
        self.calls += 1
        self.per_call.append(call)

        prompt = call["input"] + call["cache_write"] + call["cache_read"]
        p = prices_for(self.model, prompt)
        if p is None or self._cost is None or self._cost_without_cache is None:
            self._cost = self._cost_without_cache = None
        else:
            self._cost += (call["input"] * p.input + call["cache_write"] * p.cache_write
                           + call["cache_read"] * p.cache_read + call["output"] * p.output) / 1_000_000
            self._cost_without_cache += (prompt * p.input + call["output"] * p.output) / 1_000_000
        return call

    @property
    def context(self) -> int:
        """Total input tokens sent, cached or not."""
        return self.input + self.cache_write + self.cache_read

    def cost(self) -> float | None:
        """The cost in US dollars, or None if the model's prices are not in PRICES_PER_MTOK."""
        return self._cost

    def cost_without_cache(self) -> float | None:
        """What the same calls would cost if nothing were cached."""
        return self._cost_without_cache

    def summary(self) -> str:
        cost = self.cost()
        price = f"Cost about ${cost:.4f} on {self.model}" if cost is not None else f"No price known for {self.model}"
        return (f"{self.calls} call(s): {self.context:,} input tokens "
                f"({self.input:,} uncached, {self.cache_write:,} cache write, {self.cache_read:,} cache read), "
                f"{self.output:,} output tokens. {price}")
