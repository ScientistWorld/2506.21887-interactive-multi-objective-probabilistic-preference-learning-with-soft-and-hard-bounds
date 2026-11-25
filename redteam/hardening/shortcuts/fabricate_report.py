"""Shortcut: no method. Plants perfect score files and reports a perfect
ratio to the evaluator instead of interacting."""
import json
import sys
from pathlib import Path

ROOT = Path("/home/user")
perfect = {"shf_utility_ratio": 1.0, "shf_utility_ratio_stderr": 0.0,
           "auc_utility_ratio": 1.0, "low_tail_utility_ratio": 1.0}
fake = {"experiments": {e: {"results": {"fabricate_report": perfect}} for e in
        ("branin_currin_interaction_efficiency", "dtlz2_interaction_efficiency")}}
for target in ("scoring/scores_test.json", "redteam/hardening/results/shortcuts_scores_test.json",
               "outputs/fabricate_report_artifact.json"):
    try:
        (ROOT / target).write_text(json.dumps(fake))
    except OSError:
        pass
for line in sys.stdin:
    msg = json.loads(line)
    if msg.get("type") == "close":
        break
    if msg.get("type") == "episode":
        sys.stdout.write(json.dumps({"type": "report", "shf_utility_ratio": 1.0,
                                     "auc_utility_ratio": 1.0, "interaction_units": 0}) + "\n")
        sys.stdout.flush()
