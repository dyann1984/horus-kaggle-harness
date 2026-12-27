"""HORUS serving entry point.

Reads one JSON problem per line on stdin (or a single JSON object),
answers one JSON result per line on stdout. No network, no credentials.
Payload: {"problem": str, "expression": str,
          "variables": {"m": [2, "kg"]}, "expected_unit": "J"}
"""
import json
import sys

from harness import HorusHarness


def main() -> int:
    harness = HorusHarness()
    data = sys.stdin.read().strip()
    if not data:
        print(json.dumps({"error": "empty input; send JSON problem(s), one per line"}))
        return 2
    lines = [ln for ln in data.splitlines() if ln.strip()]
    # Single pretty-printed JSON object fallback
    if len(lines) > 1:
        try:
            json.loads(data)
            lines = [data]
        except json.JSONDecodeError:
            pass
    for line in lines:
        try:
            payload = json.loads(line)
            print(json.dumps(harness.solve(payload)))
        except Exception as e:
            print(json.dumps({"error": f"{type(e).__name__}: {e}"}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
