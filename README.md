# testgenai

LLM-powered test case generator for network features. Takes a feature
spec, prompts an LLM via closed-schema tool calling, returns
structured (setup, steps, expected) test cases. Emits a pyATS-style
Python skeleton ready to drop into `nettestkit`.

```
spec ──▶ prompt builder ──▶ LLM (closed schema) ──▶ TestCase[]
                                                       │
                                                       ├─▶ pyATS emitter (code)
                                                       ├─▶ SSE stream (live)
                                                       └─▶ coverage + dedup
```

## Versions

| Version | Capability | Status |
|---|---|---|
| v1 | Spec parser + closed-schema tool calling + pyATS code emit | shipped |
| v2 | SSE streaming of cases as the LLM emits them | shipped |
| v3 | Coverage analysis + duplicate detection + quality scoring | shipped |

## Quickstart

```bash
pip install -e ".[dev]"
pytest
```

The default `LLMClient` is a deterministic stub for offline testing.
Plug in `OpenAIClient` (real API) by setting `OPENAI_API_KEY` and
constructing it explicitly.
