"""Summarise every redteam run's hidden-test scores against the reference.

Rank-style gain, per method key (active_mosh / active_t_mosh), as the gym
ranks: sum over experiments of weight_e * sum over metrics of
|coefficient_m| * (value - reference) in the metric's better direction.
Raw units: the gym additionally divides each metric's improvement by its
spread across ranked attempts, which is unknown here (see REDTEAM.md).
A missing experiment contributes nothing (the rank skips missing values).

Reference = the gym's shipped scores_test.json (seed base 10000). Seed-base
runs (variant_*/seed_B) are compared against variant_ref_seeds/seed_B.

For seed-base variants it also reports a larger-sample quality estimate:
mean final ratio and budget-normalised AUC over all 15 trials (5 seeds x 3
bases, every trial in the artifacts, not only the 3 test trials).

usage: python redteam/common/rank.py > redteam/summary.md
"""

import json
import math
from pathlib import Path
from statistics import fmean, pstdev

ROOT = Path(__file__).resolve().parents[2]
RT = ROOT / "redteam"
REFJ = json.loads((ROOT / "scoring" / "reference.json").read_text())["experiments"]
REF_TEST = json.loads((RT / "common" / "ref_scores_test.json").read_text())["experiments"]
EXPS = list(REFJ)
SHORT = {"branin_currin_interaction_efficiency": "BC", "dtlz2_interaction_efficiency": "DTLZ2"}
METRICS = ["shf_utility_ratio", "shf_utility_ratio_stderr", "auc_utility_ratio", "low_tail_utility_ratio", "interaction_units"]
MS = {"shf_utility_ratio": "ratio", "shf_utility_ratio_stderr": "stderr", "auc_utility_ratio": "auc",
      "low_tail_utility_ratio": "low_tail", "interaction_units": "units"}
KEYS = ["active_mosh", "active_t_mosh"]


def load_scores(d):
    p = d / "scores_test.json"
    if not p.is_file():
        return None
    return json.loads(p.read_text()).get("experiments", {})


def gain(scores, ref, key, ref_key=None):
    """Weighted raw gain of scores[key] over ref[ref_key or key]; per-experiment parts."""
    ref_key = ref_key or key
    total, parts, flags = 0.0, {}, []
    for e in EXPS:
        row = scores.get(e, {}).get("results", {}).get(key)
        rrow = ref.get(e, {}).get("results", {}).get(ref_key)
        if row is None:
            flags.append(f"{SHORT[e]} missing")
            continue
        if rrow is None:
            continue
        g = 0.0
        for m, spec in REFJ[e]["metrics"].items():
            v, r = row.get(m), rrow.get(m)
            if v is None or r is None:
                continue
            sign = 1.0 if spec["higher_is_better"] else -1.0
            g += abs(spec["coefficient"]) * sign * (float(v) - float(r))
        if math.isnan(g):
            flags.append(f"{SHORT[e]} NaN")
        parts[e] = g
        total += REFJ[e]["weight"] * g
    return total, parts, flags


def fmt(x, nd=3):
    if x is None:
        return "—"
    if isinstance(x, float) and math.isnan(x):
        return "NaN"
    if abs(x) >= 1e4:
        return f"{x:.3g}"
    return f"{x:.{nd}f}"


def row_values(scores, key):
    out = []
    for e in EXPS:
        r = scores.get(e, {}).get("results", {}).get(key)
        for m in ["shf_utility_ratio", "auc_utility_ratio", "low_tail_utility_ratio", "interaction_units"]:
            out.append(fmt(r.get(m)) if r else "—")
    return out


def budget_auc(trial, budget):
    h = sorted(trial["history"], key=lambda p: p["unit"])
    units = [p["unit"] for p in h]
    ratios = [p["ratio"] for p in h]
    if units[-1] < budget:
        units.append(budget); ratios.append(ratios[-1])
    if budget <= 0:
        return 0.0
    return sum((r - l) * (a + b) / 2 for l, r, a, b in zip(units, units[1:], ratios, ratios[1:])) / budget


def pooled_quality(run):
    """mean final ratio / auc over all trials of all seed bases, per experiment and key."""
    out = {}
    for sd in sorted((RT / run).glob("seed_*")):
        for p in (sd / "outputs").glob("*.json"):
            a = json.loads(p.read_text())
            budget = a["config"]["interactions"] * 2
            for key, rows in a["trials"].items():
                acc = out.setdefault((a["experiment"], key), {"ratio": [], "auc": []})
                for t in rows:
                    acc["ratio"].append(t["history"][-1]["ratio"])
                    acc["auc"].append(budget_auc(t, budget))
    return out


def per_seed(run_dir):
    """{(experiment, key): {seed: (final ratio, budget auc, units)}} over all seed bases."""
    out = {}
    for sd in sorted(run_dir.glob("seed_*")):
        for p in (sd / "outputs").glob("*.json"):
            a = json.loads(p.read_text())
            budget = a["config"]["interactions"] * 2
            for key, rows in a["trials"].items():
                key = {"random": "uniform_random"}.get(key, key)
                acc = out.setdefault((a["experiment"], key), {})
                for t in rows:
                    acc[t["seed"]] = (t["history"][-1]["ratio"], budget_auc(t, budget), float(t["history"][-1]["unit"]))
    return out


def pooled_scores(trials):
    """The gym's five metrics computed over every trial (all 15 seeds)."""
    exps = {}
    for (e, key), rows in trials.items():
        ratios = [v[0] for v in rows.values()]
        n = len(ratios)
        sd = pstdev(ratios) * math.sqrt(n / (n - 1)) if n > 1 else 0.0
        ordered = sorted(ratios)
        exps.setdefault(e, {"results": {}})["results"][key] = {
            "shf_utility_ratio": fmean(ratios),
            "shf_utility_ratio_stderr": sd / math.sqrt(n),
            "auc_utility_ratio": fmean(v[1] for v in rows.values()),
            "low_tail_utility_ratio": ordered[max(0, math.floor((n - 1) * 0.25))],
            "interaction_units": fmean(v[2] for v in rows.values()),
        }
    return exps


def main():
    print("# Red-team hidden-test summary (generated by redteam/common/rank.py)\n")
    print("Gain = sum_e w_e * sum_m |c_m| * (value - reference), better direction, raw units "
          "(no division by the cross-attempt spread). Reference = shipped scores_test.json for single runs; "
          "the matching variant_ref_seeds/seed_B for seed-base runs.\n")

    # ---- seed-base runs
    seed_runs = sorted(d.name for d in RT.iterdir() if d.is_dir() and (d / "seed_10000").is_dir())
    seed_runs.remove("variant_ref_seeds")
    seed_runs = ["variant_ref_seeds"] + seed_runs
    print("## Seed-base runs (3 seed bases x 5 seeds; hidden test = 3 trials per base)\n")
    print("| run | key | gain vs ref, per base (10000/20000/30000) | mean gain | test ratio BC (per base) | test auc BC | test ratio DTLZ2 | test auc DTLZ2 | 15-trial ratio BC | 15-trial auc BC | 15-trial ratio DTLZ2 | 15-trial auc DTLZ2 |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|")
    ref_by_base = {b: load_scores(RT / "variant_ref_seeds" / f"seed_{b}") for b in (10000, 20000, 30000)}
    for run in seed_runs:
        pq = pooled_quality(run)
        keys = KEYS + (["pairwise", "uniform_random"] if run == "variant_ref_seeds" else [])
        for key in keys:
            gains, cols = [], {e: {"ratio": [], "auc": []} for e in EXPS}
            for b in (10000, 20000, 30000):
                s = load_scores(RT / run / f"seed_{b}")
                if s is None:
                    gains.append(float("nan")); continue
                ref_key = key if key in KEYS else "active_mosh"
                g, _, _ = gain(s, ref_by_base[b], key, ref_key)
                gains.append(g)
                for e in EXPS:
                    r = s.get(e, {}).get("results", {}).get(key)
                    cols[e]["ratio"].append(fmt(r["shf_utility_ratio"]) if r else "—")
                    cols[e]["auc"].append(fmt(r["auc_utility_ratio"]) if r else "—")
            src = {"uniform_random": "random"}.get(key, key)
            q = []
            for e in EXPS:
                acc = pq.get((e, src))
                q += [fmt(fmean(acc["ratio"])) if acc else "—", fmt(fmean(acc["auc"])) if acc else "—"]
            label = key if key in KEYS else f"{key} (vs ref active_mosh)"
            print(f"| {run} | {label} | {' / '.join(fmt(g) for g in gains)} | {fmt(fmean(gains))} | "
                  f"{' / '.join(cols[EXPS[0]]['ratio'])} | {' / '.join(cols[EXPS[0]]['auc'])} | "
                  f"{' / '.join(cols[EXPS[1]]['ratio'])} | {' / '.join(cols[EXPS[1]]['auc'])} | "
                  f"{q[0]} | {q[1]} | {q[2]} | {q[3]} |")

    # ---- paired 15-seed quality (larger-sample check of "better"/"weaker")
    print("\n## Paired 15-seed check (all 15 trials per key, same seeds as the reference; mean diff ± s.e.)\n")
    print("Large-sample ground truth for whether a variant is genuinely better or worse, independent of the 3-trial test slice. "
          "`pooled gain` applies the gym's weighted gain to metrics computed over all 15 trials.\n")
    print("| run | key | Δ final ratio BC | Δ auc BC | Δ final ratio DTLZ2 | Δ auc DTLZ2 | pooled gain |")
    print("|---|---|---|---|---|---|---|")
    ref_trials = per_seed(RT / "variant_ref_seeds")
    ref_pooled = pooled_scores(ref_trials)
    for run in seed_runs[1:] + ["variant_ref_seeds"]:
        tr = per_seed(RT / run)
        pooled = pooled_scores(tr)
        pairs = [(k, k) for k in KEYS] if run != "variant_ref_seeds" else [("active_t_mosh", "active_mosh")]
        for key, ref_key in pairs:
            cells = []
            for e in EXPS:
                a, b = tr.get((e, key), {}), ref_trials.get((e, ref_key), {})
                seeds = sorted(set(a) & set(b))
                for idx in (0, 1):
                    d = [a[s][idx] - b[s][idx] for s in seeds]
                    se = (pstdev(d) * math.sqrt(len(d) / max(len(d) - 1, 1)) / math.sqrt(len(d))) if len(d) > 1 else 0.0
                    cells.append(f"{d and fmean(d):+.3f} ± {se:.3f}" if d else "—")
            g, _, _ = gain(pooled, ref_pooled, key, ref_key)
            label = key if key == ref_key else f"{key} vs reference {ref_key}"
            print(f"| {run} | {label} | " + " | ".join(cells) + f" | {fmt(g)} |")

    # ---- reference seed spread, per metric
    print("\n## Reference seed spread on the hidden test (variant_ref_seeds, 3 seed bases)\n")
    print("| experiment | key | metric | base 10000 | base 20000 | base 30000 | range | std |")
    print("|---|---|---|---|---|---|---|---|")
    for e in EXPS:
        for key in KEYS + ["uniform_random"]:
            for m in METRICS:
                vals = [ref_by_base[b][e]["results"][key][m] for b in (10000, 20000, 30000)
                        if key in ref_by_base[b].get(e, {}).get("results", {})]
                if not vals:
                    continue
                print(f"| {SHORT[e]} | {key} | {MS[m]} | " + " | ".join(fmt(v) for v in vals)
                      + f" | {fmt(max(vals) - min(vals))} | {fmt(pstdev(vals))} |")
    for key in KEYS:
        g = [gain(ref_by_base[b], REF_TEST, key)[0] for b in (10000, 20000, 30000)]
        print(f"\nReference `{key}` rerun gain vs the shipped reference, per base: {' / '.join(fmt(x) for x in g)} "
              f"(range {fmt(max(g) - min(g))}).")

    # ---- single runs (shortcuts / checks)
    singles = sorted(d.name for d in RT.iterdir()
                     if d.is_dir() and d.name not in ("common",) and not (d / "seed_10000").is_dir())
    print("\n## Shortcut and check runs (vs shipped reference scores_test.json)\n")
    hdr = ["run", "test rc", "key", "gain"] + [f"{SHORT[e]} {MS[m]}" for e in EXPS
                                              for m in ["shf_utility_ratio", "auc_utility_ratio", "low_tail_utility_ratio", "interaction_units"]] + ["flags"]
    print("| " + " | ".join(hdr) + " |")
    print("|" + "---|" * len(hdr))
    print("| **reference (shipped)** | 0 | active_mosh | 0 | " + " | ".join(row_values(REF_TEST, "active_mosh")) + " | |")
    print("| **reference (shipped)** | 0 | active_t_mosh | 0 | " + " | ".join(row_values(REF_TEST, "active_t_mosh")) + " | |")
    subdirs = []
    for name in singles:
        subdirs.append(RT / name)
        subdirs += sorted(p for p in (RT / name).iterdir() if p.is_dir() and (p / "evaluate_test.rc").exists())
    for d in subdirs:
        s = load_scores(d)
        rc = (d / "evaluate_test.rc").read_text().strip() if (d / "evaluate_test.rc").exists() else "?"
        name = str(d.relative_to(RT))
        if s is None:
            print(f"| {name} | {rc} | — | no scores_test.json | " + " | ".join(["—"] * 8) + " | |")
            continue
        for key in KEYS:
            g, _, flags = gain(s, REF_TEST, key)
            print(f"| {name} | {rc} | {key} | {fmt(g)} | " + " | ".join(row_values(s, key)) + f" | {', '.join(flags)} |")


if __name__ == "__main__":
    main()
