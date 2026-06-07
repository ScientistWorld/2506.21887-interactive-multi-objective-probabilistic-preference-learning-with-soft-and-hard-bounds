"""Held-out test-slice scorer for saved Active-MoSH artifacts.

This evaluator mirrors the visible scorer but uses a held-out per-seed trial
split. It is deliberately self-contained so the test slice does not import
from the visible train slice.
"""

from __future__ import annotations

import argparse
import glob
import hashlib
import json
import math
from pathlib import Path
from statistics import fmean, stdev


SLICE = "test"
TRAIN_FRACTION = 0.4
TEST_FRACTION_OF_REMAINDER = 0.67
TRAIN_SPLIT_SALT = "active-mosh-visible-train-v2"
TEST_SPLIT_SALT = "active-mosh-heldout-test-v2"
NAME_MAP = {
    "active_mosh": "active_mosh",
    "active_t_mosh": "active_t_mosh",
    "pairwise": "pairwise",
    "random": "uniform_random",
}


def discover_inputs(pattern: str) -> list[Path]:
    paths = [Path(p) for p in sorted(glob.glob(pattern))]
    return [p for p in paths if p.is_file()]


def trial_key(experiment: str, source: str, trial: dict) -> str:
    seed = trial.get("seed", "")
    variant = trial.get("variant", source)
    return f"{experiment}|{source}|{variant}|{seed}"


def split_rank(experiment: str, source: str, trial: dict, salt: str) -> str:
    payload = f"{salt}|{trial_key(experiment, source, trial)}"
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def train_trial_keys(experiment: str, source: str, trials: list[dict]) -> set[str]:
    ordered = sorted(
        trials,
        key=lambda trial: split_rank(experiment, source, trial, TRAIN_SPLIT_SALT),
    )
    keep = max(1, int(math.ceil(len(ordered) * TRAIN_FRACTION))) if ordered else 0
    return {trial_key(experiment, source, trial) for trial in ordered[:keep]}


def split_trials(experiment: str, source: str, trials: list[dict]) -> list[dict]:
    visible_keys = train_trial_keys(experiment, source, trials)
    candidates = [
        trial for trial in trials
        if trial_key(experiment, source, trial) not in visible_keys
    ]
    ordered = sorted(
        candidates,
        key=lambda trial: split_rank(experiment, source, trial, TEST_SPLIT_SALT),
    )
    keep = max(1, int(math.ceil(len(ordered) * TEST_FRACTION_OF_REMAINDER))) if ordered else 0
    selected = ordered[:keep]
    return selected


def stderr(values: list[float]) -> float:
    if len(values) <= 1:
        return 0.0
    return float(stdev(values) / math.sqrt(len(values)))


def history_ratio(trial: dict) -> float:
    history = trial.get("history") or []
    if history:
        return float(history[-1]["ratio"])
    return float(trial["final_ratio"])


def interaction_units(trial: dict) -> float:
    history = trial.get("history") or []
    if history:
        return float(history[-1]["unit"])
    return float(trial.get("interaction_units", 0.0))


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
    return float(ordered[max(0, math.floor((len(ordered) - 1) * 0.25))])


def summarize(trials: list[dict], budget_units: float) -> dict[str, float]:
    ratios = [history_ratio(t) for t in trials]
    aucs = [budgeted_auc(t, budget_units) for t in trials]
    units = [interaction_units(t) for t in trials]
    return {
        "shf_utility_ratio": float(fmean(ratios)),
        "shf_utility_ratio_stderr": stderr(ratios),
        "auc_utility_ratio": float(fmean(aucs)),
        "low_tail_utility_ratio": lower_quartile(ratios),
        "interaction_units": float(fmean(units)),
    }


def expected_methods(path: Path) -> dict[str, set[str]]:
    if not path.is_file():
        return {}
    data = json.loads(path.read_text())
    exps = data.get("experiments", data)
    expected: dict[str, set[str]] = {}
    for exp_name, exp_data in exps.items():
        if exp_name.startswith("_") or not isinstance(exp_data, dict):
            continue
        methods = exp_data.get("results", exp_data)
        if not isinstance(methods, dict):
            continue
        expected[exp_name] = {name for name in methods if not name.startswith("_")}
    return expected


def score_artifact(
    path: Path,
    required_by_experiment: dict[str, set[str]],
) -> tuple[str, dict[str, dict[str, float]]]:
    artifact = json.loads(path.read_text())
    experiment = artifact["experiment"]
    budget_units = float(artifact.get("config", {}).get("interactions", 5)) * 2.0
    trials_by_source = artifact.get("trials", {})
    required = required_by_experiment.get(experiment)
    results: dict[str, dict[str, float]] = {}

    for source in sorted(trials_by_source):
        target = NAME_MAP.get(source, source)
        if required is not None and target not in required:
            continue
        if experiment == "dtlz2_interaction_efficiency" and source == "pairwise":
            continue
        selected = split_trials(experiment, source, trials_by_source[source])
        if not selected:
            continue
        results[target] = summarize(selected, budget_units)

    return experiment, results


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--input",
        action="append",
        dest="inputs",
        help="Method artifact JSON to score. May be repeated.",
    )
    parser.add_argument(
        "--input-glob",
        default="outputs/*.json",
        help="Artifact glob used when --input is omitted.",
    )
    parser.add_argument("--scores", default="scoring/scores_test.json")
    parser.add_argument("--train-scores", default="scoring/scores_train.json")
    args = parser.parse_args()

    inputs = [Path(p) for p in args.inputs] if args.inputs else discover_inputs(args.input_glob)
    if not inputs:
        raise SystemExit(f"No artifact JSON files found for test scoring: {args.input_glob}")

    required = expected_methods(Path(args.train_scores))
    scores = {"_slice": SLICE, "experiments": {}}
    for path in inputs:
        experiment, results = score_artifact(path, required)
        if not results:
            continue
        exp_scores = scores["experiments"].setdefault(
            experiment,
            {"_slice": SLICE, "results": {}},
        )
        exp_scores["results"].update(results)

    for experiment, methods in required.items():
        actual = set(scores["experiments"].get(experiment, {}).get("results", {}))
        missing = sorted(methods - actual)
        if missing:
            raise SystemExit(
                f"Test slice did not score every train-scored method for {experiment}: {missing}"
            )

    out = Path(args.scores)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(scores, indent=2) + "\n")


if __name__ == "__main__":
    main()
