"""Closed Pydantic schemas for the LLM tool call.

The LLM is constrained to emit exactly this shape — no free-form
text, no extra fields, no nested ambiguity. Closing the schema is the
single most important reliability lever in tool calling: if the
function definition is fuzzy, the model fills in plausible nonsense.
"""

from __future__ import annotations

from pydantic import BaseModel, Field, field_validator


class FeatureSpec(BaseModel):
    """Input to the generator. The user describes a feature; we produce
    test cases that exercise it."""

    model_config = {"extra": "forbid"}

    name: str = Field(description="Short feature name, kebab-case.")
    summary: str = Field(description="One-paragraph description of behavior under test.")
    aspects: list[str] = Field(
        default_factory=list,
        description="Concrete sub-behaviors to cover (used for coverage scoring).",
    )

    @field_validator("name")
    @classmethod
    def _kebab(cls, v: str) -> str:
        if not v or " " in v:
            raise ValueError("name must be kebab-case (no spaces)")
        return v


class TestStep(BaseModel):
    model_config = {"extra": "forbid"}

    action: str = Field(description="Imperative one-liner, e.g. 'configure VLAN 100 on Eth1'.")
    expected: str = Field(description="Observable outcome, e.g. 'show vlan brief lists VLAN 100'.")


class TestCase(BaseModel):
    model_config = {"extra": "forbid"}

    name: str = Field(description="Concise test name (kebab-case).")
    setup: list[str] = Field(default_factory=list)
    steps: list[TestStep] = Field(min_length=1)
    teardown: list[str] = Field(default_factory=list)
    aspects: list[str] = Field(
        default_factory=list,
        description="Aspect tags from the spec that this case covers.",
    )

    @field_validator("name")
    @classmethod
    def _kebab(cls, v: str) -> str:
        if not v or " " in v:
            raise ValueError("name must be kebab-case (no spaces)")
        return v


class GeneratorOutput(BaseModel):
    """The single function-call payload returned by the LLM."""

    model_config = {"extra": "forbid"}

    cases: list[TestCase]


# Pytest discovers any class starting with `Test`. Opt out so it
# doesn't try to instantiate our pydantic models as test classes.
TestCase.__test__ = False  # type: ignore[attr-defined]
TestStep.__test__ = False  # type: ignore[attr-defined]
