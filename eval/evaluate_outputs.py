"""Evaluate method artifacts for the Active-MoSH reproduction gym."""

from __future__ import annotations

import argparse
import json
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", default="outputs/active_mosh_branin_currin.json")
    parser.add_argument("--scores", default="scoring/scores.json")
    args = parser.parse_args()

    artifact = json.loads(Path(args.input).read_text())
    summaries = artifact["summaries"]
    results = {}
    name_map = {
        "active_mosh": "active_mosh",
        "active_t_mosh": "active_t_mosh",
        "pairwise": "pairwise",
        "random": "uniform_random",
    }
    for source, target in name_map.items():
        if source not in summaries:
            continue
        s = summaries[source]
        results[target] = {
            "shf_utility_ratio": s["shf_utility_ratio"],
            "shf_utility_ratio_stderr": s["shf_utility_ratio_stderr"],
            "total_evaluations": s["total_evaluations"],
        }

    scores = {
        "experiments": {
            "branin_currin_interaction_efficiency": {
                "results": results
            }
        }
    }
    out = Path(args.scores)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(scores, indent=2))


if __name__ == "__main__":
    main()
