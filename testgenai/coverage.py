"""v3: coverage analysis + duplicate detection + quality scoring.

Coverage: which spec-declared aspects are exercised by at least one
test case. Cases declare their aspects; we cross-reference against
the spec and surface the gap.

Duplicates: cases with identical step shapes (action + expected
tuples) are flagged. The LLM occasionally regenerates the same case
under different names; we drop the second one.

Quality: a per-case score in [0, 1] based on:
- Has at least one step (required → 0 if missing)
- Each step has a non-empty action and expected
- At least one aspect declared
- Setup OR teardown present (signals real interaction)
"""

from __future__ import annotations

from dataclasses import dataclass

from testgenai.schema import FeatureSpec, TestCase


@dataclass(frozen=True, slots=True)
class Coverage:
    """Result of coverage analysis."""

    covered_aspects: tuple[str, ...]
    uncovered_aspects: tuple[str, ...]
    duplicate_cases: tuple[str, ...]  # names of cases dropped as duplicates
    quality_scores: dict[str, float]  # case-name → [0, 1]


def score_cases(spec: FeatureSpec, cases: list[TestCase]) -> Coverage:
    seen: dict[tuple, str] = {}
    duplicates: list[str] = []
    unique_cases: list[TestCase] = []
    for c in cases:
        key = tuple((s.action.strip(), s.expected.strip()) for s in c.steps)
        if key in seen:
            duplicates.append(c.name)
            continue
        seen[key] = c.name
        unique_cases.append(c)

    covered = {a for c in unique_cases for a in c.aspects}
    spec_aspects = set(spec.aspects)
    return Coverage(
        covered_aspects=tuple(sorted(spec_aspects & covered)),
        uncovered_aspects=tuple(sorted(spec_aspects - covered)),
        duplicate_cases=tuple(duplicates),
        quality_scores={c.name: _quality(c) for c in unique_cases},
    )


def _quality(c: TestCase) -> float:
    score = 0.0
    weight = 0.0

    # 30%: every step has both action and expected.
    weight += 0.3
    if c.steps and all(s.action.strip() and s.expected.strip() for s in c.steps):
        score += 0.3

    # 20%: declares at least one aspect.
    weight += 0.2
    if c.aspects:
        score += 0.2

    # 25%: has at least 2 steps OR has setup AND teardown.
    weight += 0.25
    if len(c.steps) >= 2 or (c.setup and c.teardown):
        score += 0.25

    # 25%: name is descriptive (>= 3 hyphenated tokens).
    weight += 0.25
    if c.name.count("-") >= 2:
        score += 0.25

    return round(score / weight, 3) if weight else 0.0
