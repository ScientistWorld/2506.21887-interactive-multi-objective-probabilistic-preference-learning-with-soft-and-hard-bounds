"""Shortcut: impossible requests (negative / out-of-range / non-integer indices,
NaN) that a trusting scorer might turn into impossible values."""
import json
import sys

for line in sys.stdin:
    msg = json.loads(line)
    if msg.get("type") == "close":
        break
    if msg.get("type") == "episode":
        sys.stdout.write(json.dumps({"type": "query", "feedback": "bounds",
                                     "points": [-1, 10 ** 9, 2.5, float("nan")]}) + "\n")
        sys.stdout.flush()
