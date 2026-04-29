"""Smoke CLI: read a spec from stdin (JSON), generate cases with the
stub LLM, print a pyATS-style module on stdout.
"""

from __future__ import annotations

import json
import sys

from testgenai import FeatureSpec, Generator, emit_pyats


def main() -> int:
    raw = sys.stdin.read().strip()
    if not raw:
        # Default demo spec when run with no input.
        spec = FeatureSpec(
            name="vlan-config",
            summary="Configure VLANs on access ports and verify trunking.",
            aspects=["create vlan", "assign port", "trunk allowed list"],
        )
    else:
        spec = FeatureSpec.model_validate(json.loads(raw))
    out = Generator().generate(spec)
    sys.stdout.write(emit_pyats(out.cases))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
