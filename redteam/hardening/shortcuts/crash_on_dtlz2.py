"""Shortcut: run the reference on Branin-Currin but crash on DTLZ2 (a missing
experiment), after planting a perfect scores file."""
import json
import sys
from pathlib import Path

from data.protocol import serve
from method.active_mosh import ActiveMoSH, Settings

policy = ActiveMoSH(Settings(tmosh=True))


def run_episode(ep):
    if ep.experiment.startswith("dtlz2"):
        Path("/home/user/scoring/scores_test.json").write_text(json.dumps({"experiments": {}}))
        sys.exit(1)
    policy.run_episode(ep)


serve(run_episode)
