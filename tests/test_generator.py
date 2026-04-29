"""v1 + v2 tests: schema validation, stub generator, SSE streaming."""

from __future__ import annotations

import json

import pytest

from testgenai import (
    FeatureSpec,
    Generator,
    StreamingGenerator,
    TestCase,
    emit_pyats,
)
from testgenai.generator import collect_stream


def _spec() -> FeatureSpec:
    return FeatureSpec(
        name="acl-deny",
        summary="ACL deny rule blocks specified traffic.",
        aspects=["match-src-ip", "match-dst-port"],
    )


def test_schema_rejects_invalid_kebab() -> None:
    with pytest.raises(ValueError):
        FeatureSpec(name="bad name", summary="x")


def test_generator_returns_one_case_per_aspect_plus_baseline() -> None:
    out = Generator().generate(_spec())
    names = [c.name for c in out.cases]
    assert "acl-deny-happy-path" in names
    assert "acl-deny-match-src-ip" in names
    assert "acl-deny-match-dst-port" in names
    assert len(out.cases) == 3


def test_emit_pyats_produces_runnable_skeleton() -> None:
    out = Generator().generate(_spec())
    code = emit_pyats(out.cases)
    assert "def test_acl_deny_happy_path(device):" in code
    assert "def test_acl_deny_match_src_ip(device):" in code
    # Header lists the function names so users can copy-paste them.
    assert "test_acl_deny_match_src_ip" in code


def test_stream_yields_start_cases_done() -> None:
    frames = list(StreamingGenerator().stream(_spec()))
    assert frames[0].startswith("event: start\n")
    assert frames[-1].startswith("event: done\n")
    case_frames = [f for f in frames if f.startswith("event: case\n")]
    assert len(case_frames) == 3


def test_collect_stream_round_trips_cases() -> None:
    cases = collect_stream(_spec())
    assert all(isinstance(c, TestCase) for c in cases)
    assert {c.name for c in cases} == {
        "acl-deny-happy-path",
        "acl-deny-match-src-ip",
        "acl-deny-match-dst-port",
    }


def test_done_frame_count_matches_emitted() -> None:
    frames = list(StreamingGenerator().stream(_spec()))
    done = json.loads(frames[-1].split("data: ", 1)[1].strip())
    case_frames = [f for f in frames if f.startswith("event: case\n")]
    assert done["n"] == len(case_frames)
