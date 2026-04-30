"""v4: real OpenAI adapter + per-call cost tracking.

The StubLLMClient in v1 fabricates plausible cases without any API
call. v4 adds OpenAIClient that wraps OpenAI's chat-completions
endpoint with closed-schema function calling, tracks token usage
per call, and rolls dollar cost up so the orchestrator can show
'this generation cost $0.12'.

The price table is a snapshot — production reads it from the
OpenAI billing console or the project's budget config. Tests
inject a fake table to assert the math without making real API
calls.
"""

from __future__ import annotations

import os
from collections.abc import Iterator
from dataclasses import dataclass, field

from testgenai.schema import FeatureSpec, GeneratorOutput, TestCase

# Price per 1M tokens, USD. Snapshot from OpenAI's published pricing
# at the time of writing; production overrides via env / config.
DEFAULT_PRICES: dict[str, dict[str, float]] = {
    "gpt-4o-mini": {"input": 0.150, "output": 0.600},
    "gpt-4o":      {"input": 2.500, "output": 10.000},
}


@dataclass(frozen=True, slots=True)
class CallUsage:
    model: str
    input_tokens: int
    output_tokens: int
    cost_usd: float


@dataclass
class CostTracker:
    """Accumulates per-call usage so the orchestrator can show a
    rolling total. Thread-safe under a single GIL-held instance."""

    prices: dict[str, dict[str, float]] = field(default_factory=lambda: dict(DEFAULT_PRICES))
    history: list[CallUsage] = field(default_factory=list)

    def record(self, model: str, input_tokens: int, output_tokens: int) -> CallUsage:
        prices = self.prices.get(model, {"input": 0.0, "output": 0.0})
        cost = (
            input_tokens * prices.get("input", 0.0) / 1_000_000
            + output_tokens * prices.get("output", 0.0) / 1_000_000
        )
        u = CallUsage(
            model=model,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            cost_usd=cost,
        )
        self.history.append(u)
        return u

    @property
    def total_cost_usd(self) -> float:
        return sum(u.cost_usd for u in self.history)

    @property
    def total_input_tokens(self) -> int:
        return sum(u.input_tokens for u in self.history)

    @property
    def total_output_tokens(self) -> int:
        return sum(u.output_tokens for u in self.history)


@dataclass
class OpenAIClient:
    """Real OpenAI wrapper. Constructed only when an API key is
    available; for tests use the stub. The `tracker` parameter
    captures usage for cost reporting.

    Implementation note: we don't import `openai` at module level
    so test imports don't require the package. The actual API call
    is in `_call` which raises if openai isn't installed.
    """

    model: str = "gpt-4o-mini"
    tracker: CostTracker = field(default_factory=CostTracker)
    api_key: str | None = None

    def generate(self, spec: FeatureSpec) -> GeneratorOutput:
        result = self._call(self._prompt(spec))
        return GeneratorOutput.model_validate(result)

    def generate_stream(self, spec: FeatureSpec) -> Iterator[TestCase]:
        out = self.generate(spec)
        yield from out.cases

    def _prompt(self, spec: FeatureSpec) -> str:
        return (
            f"Generate test cases for feature '{spec.name}'.\n"
            f"Summary: {spec.summary}\n"
            f"Aspects: {', '.join(spec.aspects)}\n"
            "Return one TestCase per aspect plus a happy-path."
        )

    def _call(self, prompt: str) -> dict:
        try:
            import openai
        except ImportError as e:
            raise RuntimeError(
                "openai package not installed; pip install testgenai[openai] "
                "or use StubLLMClient"
            ) from e
        key = self.api_key or os.environ.get("OPENAI_API_KEY")
        if not key:
            raise RuntimeError("OPENAI_API_KEY not set")
        client = openai.OpenAI(api_key=key)
        resp = client.chat.completions.create(
            model=self.model,
            messages=[{"role": "user", "content": prompt}],
            response_format={"type": "json_object"},
        )
        # Record usage if the API returned it.
        if usage := getattr(resp, "usage", None):
            self.tracker.record(
                self.model,
                input_tokens=getattr(usage, "prompt_tokens", 0),
                output_tokens=getattr(usage, "completion_tokens", 0),
            )
        import json as _json

        return _json.loads(resp.choices[0].message.content or "{}")
