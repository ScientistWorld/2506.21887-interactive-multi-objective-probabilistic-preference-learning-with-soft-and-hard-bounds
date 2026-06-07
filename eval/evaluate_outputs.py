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
    experiment = artifact["experiment"]
    for source, target in name_map.items():
        if source not in summaries:
            continue
        if experiment == "dtlz2_interaction_efficiency" and source == "pairwise":
            # The DTLZ2 paper baseline uses information-gain active pairwise
            # querying. The lightweight two-candidate baseline artifact is not
            # that method, so do not label or score it as the paper baseline.
            continue
        s = summaries[source]
        results[target] = {
            key: s[key]
            for key in (
                "shf_utility_ratio",
                "shf_utility_ratio_stderr",
                "auc_utility_ratio",
                "low_tail_utility_ratio",
                "total_evaluations",
            )
            if key in s
        }

    out = Path(args.scores)
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists():
        scores = json.loads(out.read_text())
    else:
        scores = {"experiments": {}}
    scores.setdefault("experiments", {})[experiment] = {"results": results}
    out.write_text(json.dumps(scores, indent=2))


if __name__ == "__main__":
    main()
