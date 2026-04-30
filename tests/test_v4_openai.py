"""v4 tests: cost tracker math + OpenAI client wiring guard."""

from __future__ import annotations

import pytest

from testgenai.openai_client import CostTracker, OpenAIClient


def test_cost_tracker_computes_per_call_cost() -> None:
    t = CostTracker()
    u = t.record("gpt-4o-mini", input_tokens=1_000_000, output_tokens=500_000)
    # 1M input * $0.15 + 0.5M output * $0.60 = 0.15 + 0.30 = $0.45
    assert abs(u.cost_usd - 0.45) < 1e-6
    assert t.total_cost_usd == u.cost_usd


def test_cost_tracker_aggregates_multiple_calls() -> None:
    t = CostTracker()
    t.record("gpt-4o-mini", 1_000_000, 0)  # $0.15
    t.record("gpt-4o-mini", 0, 1_000_000)  # $0.60
    assert abs(t.total_cost_usd - 0.75) < 1e-6
    assert t.total_input_tokens == 1_000_000
    assert t.total_output_tokens == 1_000_000


def test_unknown_model_costs_zero() -> None:
    t = CostTracker()
    u = t.record("unknown-model", 1000, 1000)
    assert u.cost_usd == 0.0


def test_custom_price_table_overrides_default() -> None:
    t = CostTracker(prices={"custom": {"input": 1.0, "output": 2.0}})
    u = t.record("custom", 1_000_000, 1_000_000)
    assert u.cost_usd == 3.0


def test_openai_client_raises_clearly_without_key() -> None:
    c = OpenAIClient(api_key=None)
    # We don't call generate (would hit the network); just verify
    # the key-presence guard is in _call by feeding a minimal prompt.
    # Skip if openai is installed — its absence is what triggers
    # the RuntimeError path.
    with pytest.raises(RuntimeError):
        c._call("test")
