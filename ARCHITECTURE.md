# Architecture

## Closed-schema tool calling (v1)

The single most important reliability lever: the LLM is constrained
to call exactly one function whose argument schema is a closed
Pydantic model. No free-form text, no extra fields, no nested
optional surprises:

```python
class GeneratorOutput(BaseModel):
    model_config = {"extra": "forbid"}
    cases: list[TestCase]
```

When the schema is "open" (extra fields allowed, no required fields,
union types) the model fills in plausible-looking nonsense. Closing
it forces refusals where appropriate, which is desirable.

For the OpenAI client we generate the JSON Schema with
`GeneratorOutput.model_json_schema()` and pass it as the function
parameter; the platform enforces it. The stub bypasses the schema
because it's deterministic by construction.

## Streaming (v2)

`StreamingGenerator` yields three event types:

- `start`: feature name + aspect list (lets the dashboard render
  expected slots before any case lands)
- `case`: one per emitted case as the LLM streams it
- `done`: count + summary

Frames are SSE strings. The HTTP handler is one line.

## Coverage + dedup + scoring (v3)

`score_cases(spec, cases)` returns a `Coverage` record with:

- **Aspect coverage**: which spec-declared aspects appear in at
  least one case's `aspects` list. Uncovered aspects flag missing
  test cases.
- **Duplicates**: cases with identical step shapes (action +
  expected) are dropped. The LLM occasionally produces the same case
  under different names; this guards against that.
- **Quality score**: per-case [0, 1] based on (a) every step has
  both action and expected, (b) at least one aspect declared, (c)
  ≥2 steps OR setup AND teardown, (d) descriptive name (≥3
  hyphenated tokens).

The thresholds are deliberately lenient — quality scoring is meant
to surface obviously-bad cases for human review, not gate merges.

## pyATS emit (v1)

The emitter produces a Python module with one `def test_<name>(device)`
per case. Each function is a skeleton:

```python
def test_acl_deny_match_src_ip(device):
    # setup
    # enable acl-deny

    # steps
    # step: configure ACL deny rule on Eth1
    # expect: 'show access-list' lists the rule
    # TODO: assert on device.cli(...) output here

    # aspects: match-src-ip
```

The `# TODO` comments are intentional: the LLM is good at framing
test intent, but the exact CLI command and assertion shape vary by
vendor and test environment. We emit guard rails, not implementations.

A future v3.1 could fill TODOs by routing through a vendor-specific
translator (see DocSearch for related work on parsing real CLI docs).
