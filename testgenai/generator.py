"""Generators wire `LLMClient` to the spec → cases pipeline.

`Generator` is one-shot. `StreamingGenerator` yields SSE frames as
the LLM produces cases — useful in dashboards where the user pastes
a spec and watches the test suite materialize live.
"""

from __future__ import annotations

import json
from collections.abc import Iterator

from testgenai.llm import LLMClient, StubLLMClient
from testgenai.schema import FeatureSpec, GeneratorOutput, TestCase


class Generator:
    def __init__(self, llm: LLMClient | None = None):
        self.llm = llm or StubLLMClient()

    def generate(self, spec: FeatureSpec) -> GeneratorOutput:
        return self.llm.generate(spec)


class StreamingGenerator:
    def __init__(self, llm: LLMClient | None = None):
        self.llm = llm or StubLLMClient()

    def stream(self, spec: FeatureSpec) -> Iterator[str]:
        yield self._frame("start", {"feature": spec.name, "aspects": list(spec.aspects)})
        count = 0
        for case in self.llm.generate_stream(spec):
            count += 1
            yield self._frame("case", case.model_dump())
        yield self._frame("done", {"feature": spec.name, "n": count})

    @staticmethod
    def _frame(event: str, data: dict | list) -> str:
        return f"event: {event}\ndata: {json.dumps(data, separators=(',', ':'))}\n\n"


def collect_stream(spec: FeatureSpec, gen: StreamingGenerator | None = None) -> list[TestCase]:
    g = gen or StreamingGenerator()
    cases: list[TestCase] = []
    for frame in g.stream(spec):
        if frame.startswith("event: case\n"):
            payload = frame.split("data: ", 1)[1].strip()
            cases.append(TestCase.model_validate(json.loads(payload)))
    return cases
