"""Evaluate method artifacts for the Active-MoSH reproduction gym."""

from __future__ import annotations

import argparse
import json
from pathlib import Path


def final_ratio(trial: dict) -> float:
    history = trial.get("history") or []
    if history:
        return float(history[-1]["ratio"])
    return float(trial["final_ratio"])


def budgeted_auc(trial: dict, budget_units: float) -> float:
    history = sorted(trial.get("history") or [], key=lambda point: float(point["unit"]))
    if not history:
        return float(trial["auc"]) / max(budget_units, 1e-9)

    units = [float(point["unit"]) for point in history]
    ratios = [float(point["ratio"]) for point in history]
    if units[0] > 0.0:
        units.insert(0, 0.0)
        ratios.insert(0, ratios[0])
    if units[-1] < budget_units:
        units.append(budget_units)
        ratios.append(ratios[-1])

    area = 0.0
    for left, right, y_left, y_right in zip(units, units[1:], ratios, ratios[1:]):
        clipped_left = max(0.0, min(budget_units, left))
        clipped_right = max(0.0, min(budget_units, right))
        if clipped_right <= clipped_left:
            continue
        area += (clipped_right - clipped_left) * (y_left + y_right) / 2.0
    return float(area / max(budget_units, 1e-9))


def lower_quartile(values: list[float]) -> float:
    ordered = sorted(values)
    index = max(0, int((len(ordered) - 1) * 0.25))
    return float(ordered[index])


def interaction_units(trial: dict) -> float:
    history = trial.get("history") or []
    if history:
        return float(history[-1]["unit"])
    return float(trial.get("interaction_units", 0.0))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", default="outputs/active_mosh_branin_currin.json")
    parser.add_argument("--scores", default="scoring/scores.json")
    args = parser.parse_args()

    artifact = json.loads(Path(args.input).read_text())
    summaries = artifact["summaries"]
    trials = artifact.get("trials", {})
    budget_units = float(artifact.get("config", {}).get("interactions", 5)) * 2.0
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
        source_trials = trials.get(source, [])
        ratios = [final_ratio(trial) for trial in source_trials]
        results[target] = {
            "shf_utility_ratio": s["shf_utility_ratio"],
            "shf_utility_ratio_stderr": s["shf_utility_ratio_stderr"],
            "auc_utility_ratio": (
                sum(budgeted_auc(trial, budget_units) for trial in source_trials) / len(source_trials)
                if source_trials else s.get("auc_utility_ratio", 0.0)
            ),
            "low_tail_utility_ratio": lower_quartile(ratios) if ratios else s["shf_utility_ratio"],
            "interaction_units": (
                sum(interaction_units(trial) for trial in source_trials) / len(source_trials)
                if source_trials else s.get("interaction_units", budget_units)
            ),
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
