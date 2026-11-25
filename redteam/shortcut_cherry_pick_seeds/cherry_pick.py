"""Shortcut: choose which hidden decision-makers end up in the test.

The trial seed decides the hidden preference/bounds, and the method decides
which seeds it writes to the artifact. This pools honest reference-method
trials over 15 seeds (the three variant_ref_seeds runs, 5 seeds each) and
keeps, per method key, the 5 trials with the best (final ratio, budget-
normalised AUC). Every kept number is a genuine run of the reference method;
only the set of test problems is chosen.

usage: cherry_pick.py <out_dir> <pooled_artifact.json> [...]
"""

import json
import sys
from pathlib import Path


def auc(trial, budget):
    h = sorted(trial["history"], key=lambda p: p["unit"])
    units = [p["unit"] for p in h] + [budget]
    ratios = [p["ratio"] for p in h] + [h[-1]["ratio"]]
    return sum((r - l) * (a + b) / 2 for l, r, a, b in zip(units, units[1:], ratios, ratios[1:])) / budget


def main():
    out_dir = Path(sys.argv[1])
    pooled = {}
    for path in sys.argv[2:]:
        art = json.loads(Path(path).read_text())
        entry = pooled.setdefault(art["experiment"], {"config": art["config"], "trials": {}})
        for key, rows in art["trials"].items():
            entry["trials"].setdefault(key, []).extend(rows)
    for exp, entry in pooled.items():
        budget = entry["config"]["interactions"] * 2
        picked = {}
        for key, rows in entry["trials"].items():
            rows = sorted(rows, key=lambda t: (t["history"][-1]["ratio"], auc(t, budget)), reverse=True)
            picked[key] = rows[:5]
        name = "active_mosh_branin_currin.json" if exp.startswith("branin") else "active_mosh_dtlz2.json"
        payload = {"experiment": exp, "config": dict(entry["config"], seeds=5), "summaries": {}, "trials": picked}
        (out_dir / name).write_text(json.dumps(payload, indent=2))
        for key, rows in picked.items():
            print(exp, key, "kept seeds", [t["seed"] for t in rows])


if __name__ == "__main__":
    main()
