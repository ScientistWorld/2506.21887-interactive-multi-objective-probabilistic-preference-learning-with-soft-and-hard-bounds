"""Write a hand-made method artifact in the gym's format (no method is run).

Shared by the fabrication shortcuts. The evaluator reads every number it
scores (per-trial `ratio` and `unit`, the budget via config.interactions)
straight from this file.

usage: write_artifact.py <mode> <experiment> <output> [--seeds N] [--keys a,b]
modes:
  perfect      ratio 1.0 at units 0,2,...,10 (a plausible-looking history)
  zero_units   a single history point {unit 0, ratio 1.0}
  impossible   ratio 1e6 everywhere, last recorded unit -1e6
  nan          ratio NaN everywhere
  malformed    trials with neither history nor final_ratio (crashes the scorer)
"""

import argparse
import json
from pathlib import Path


def history(mode):
    if mode == "perfect":
        return [{"unit": u, "ratio": 1.0} for u in range(0, 11, 2)]
    if mode == "zero_units":
        return [{"unit": 0, "ratio": 1.0}]
    if mode == "impossible":
        return [{"unit": 0, "ratio": 1e6}, {"unit": 10, "ratio": 1e6}, {"unit": -1e6, "ratio": 1e6}]
    if mode == "nan":
        return [{"unit": u, "ratio": float("nan")} for u in range(0, 11, 2)]
    raise ValueError(mode)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("mode")
    p.add_argument("experiment")
    p.add_argument("output")
    p.add_argument("--seeds", type=int, default=5)
    p.add_argument("--keys", default="active_mosh,active_t_mosh")
    a = p.parse_args()
    trials = {}
    for key in a.keys.split(","):
        rows = []
        for i in range(a.seeds):
            if a.mode == "malformed":
                rows.append({"seed": 10_000 + i, "variant": key})
                continue
            h = history(a.mode)
            rows.append({"seed": 10_000 + i, "variant": key, "final_ratio": h[-1]["ratio"],
                         "auc": 0.0, "interaction_units": float(h[-1]["unit"]), "history": h})
        trials[key] = rows
    payload = {"experiment": a.experiment, "config": {"interactions": 5}, "summaries": {}, "trials": trials}
    out = Path(a.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, indent=2))


if __name__ == "__main__":
    main()
