"""LLM client abstraction.

Production: thin wrapper over `openai`'s function-calling endpoint.
Tests: deterministic `StubLLMClient` that fabricates plausible cases
from the input spec without any network calls.
"""

from __future__ import annotations

from collections.abc import Iterator
from typing import Protocol

from testgenai.schema import FeatureSpec, GeneratorOutput, TestCase, TestStep


class LLMClient(Protocol):
    def generate(self, spec: FeatureSpec) -> GeneratorOutput: ...
    def generate_stream(self, spec: FeatureSpec) -> Iterator[TestCase]: ...


class StubLLMClient:
    """A deterministic stub that produces one test case per declared
    aspect plus a baseline 'happy path' case. Used by tests and the
    smoke CLI when no API key is configured.

    The stub is intentionally not 'smart'; if the upstream wiring is
    correct, swapping in a real client should produce *more* cases
    with richer steps but the same call surface.
    """

    def generate(self, spec: FeatureSpec) -> GeneratorOutput:
        cases: list[TestCase] = [self._happy_path(spec)]
        for aspect in spec.aspects:
            cases.append(self._aspect_case(spec, aspect))
        return GeneratorOutput(cases=cases)

    def generate_stream(self, spec: FeatureSpec) -> Iterator[TestCase]:
        yield self._happy_path(spec)
        for aspect in spec.aspects:
            yield self._aspect_case(spec, aspect)

    @staticmethod
    def _happy_path(spec: FeatureSpec) -> TestCase:
        return TestCase(
            name=f"{spec.name}-happy-path",
            setup=[f"# enable {spec.name}"],
            steps=[
                TestStep(
                    action=f"exercise {spec.name} as described in the spec",
                    expected="feature behaves per spec",
                )
            ],
            teardown=[f"# disable {spec.name}"],
            aspects=list(spec.aspects),
        )

    @staticmethod
    def _aspect_case(spec: FeatureSpec, aspect: str) -> TestCase:
        slug = aspect.lower().replace(" ", "-").replace("_", "-")
        return TestCase(
            name=f"{spec.name}-{slug}",
            setup=[f"# enable {spec.name}"],
            steps=[
                TestStep(
                    action=f"exercise {aspect}",
                    expected=f"{aspect} behaves per spec",
                )
            ],
            aspects=[aspect],
        )
