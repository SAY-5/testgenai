"""v3 tests: coverage analysis, duplicate detection, quality scoring."""

from __future__ import annotations

from testgenai import FeatureSpec, TestCase, TestStep, score_cases


def _case(name: str, action: str = "do x", aspects: tuple[str, ...] = ()) -> TestCase:
    return TestCase(
        name=name,
        steps=[TestStep(action=action, expected="ok")],
        aspects=list(aspects),
    )


def test_covered_and_uncovered_aspects() -> None:
    spec = FeatureSpec(name="f", summary="x", aspects=["a", "b", "c"])
    cases = [
        _case("f-a", action="do a", aspects=("a",)),
        _case("f-b", action="do b", aspects=("b",)),
    ]
    cov = score_cases(spec, cases)
    assert cov.covered_aspects == ("a", "b")
    assert cov.uncovered_aspects == ("c",)


def test_duplicate_detection_drops_second_with_same_steps() -> None:
    spec = FeatureSpec(name="f", summary="x", aspects=[])
    a = _case("a")
    b = _case("b")  # same steps as a → duplicate
    cov = score_cases(spec, [a, b])
    assert cov.duplicate_cases == ("b",)


def test_quality_score_rewards_steps_aspects_and_naming() -> None:
    spec = FeatureSpec(name="f", summary="x", aspects=["a"])
    rich = TestCase(
        name="f-rich-detailed-case",
        setup=["s"],
        teardown=["t"],
        steps=[
            TestStep(action="step 1", expected="ok 1"),
            TestStep(action="step 2", expected="ok 2"),
        ],
        aspects=["a"],
    )
    poor = TestCase(name="f-x", steps=[TestStep(action="x", expected="y")])
    cov = score_cases(spec, [rich, poor])
    assert cov.quality_scores["f-rich-detailed-case"] > cov.quality_scores["f-x"]
    assert cov.quality_scores["f-rich-detailed-case"] == 1.0
