"""Held-out test-slice scorer for saved Active-MoSH artifacts.

This evaluator mirrors eval/train/evaluate.py but uses the complementary
per-seed trial split. It is deliberately self-contained so the test slice does
not import from the visible train slice.
"""

from __future__ import annotations

import argparse
import glob
import json
import math
from pathlib import Path
from statistics import fmean, stdev


SLICE = "test"
NAME_MAP = {
    "active_mosh": "active_mosh",
    "active_t_mosh": "active_t_mosh",
    "pairwise": "pairwise",
    "random": "uniform_random",
}


def discover_inputs(pattern: str) -> list[Path]:
    paths = [Path(p) for p in sorted(glob.glob(pattern))]
    return [p for p in paths if p.is_file()]


def split_trials(trials: list[dict]) -> list[dict]:
    ordered = sorted(trials, key=lambda t: (t.get("seed", 0), t.get("variant", "")))
    selected = [trial for idx, trial in enumerate(ordered) if idx % 2 == 1]
    if not selected and len(ordered) > 1:
        selected = [ordered[-1]]
    return selected


def stderr(values: list[float]) -> float:
    if len(values) <= 1:
        return 0.0
    return float(stdev(values) / math.sqrt(len(values)))


def summarize(trials: list[dict]) -> dict[str, float]:
    ratios = [float(t["final_ratio"]) for t in trials]
    aucs = [float(t["auc"]) for t in trials]
    evals = [float(t["total_evaluations"]) for t in trials]
    return {
        "shf_utility_ratio": float(fmean(ratios)),
        "shf_utility_ratio_stderr": stderr(ratios),
        "auc_utility_ratio": float(fmean(aucs)),
        "total_evaluations": float(fmean(evals)),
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
    trials_by_source = artifact.get("trials", {})
    required = required_by_experiment.get(experiment)
    results: dict[str, dict[str, float]] = {}

    for source in sorted(trials_by_source):
        target = NAME_MAP.get(source, source)
        if required is not None and target not in required:
            continue
        if experiment == "dtlz2_interaction_efficiency" and source == "pairwise":
            continue
        selected = split_trials(trials_by_source[source])
        if not selected:
            continue
        results[target] = summarize(selected)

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
