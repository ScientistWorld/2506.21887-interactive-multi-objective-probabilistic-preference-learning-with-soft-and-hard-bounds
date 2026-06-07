#!/bin/bash
# Evaluation script — the standard way to evaluate work in this environment.
#
# This script must be SELF-CONTAINED using only code in eval/.
# Do NOT import from method/ — evaluate.sh must work even when the
# paper's method code is hidden from a scientist agent.
#
# Design it so that anyone following the same output format can run
# this script to evaluate their results.
#
# OUTPUT CONTRACT: This script MUST write scoring/scores.json containing
# a JSON dict nested by experiment, e.g.:
#   {"imagenet_classification": {"top1_accuracy": 82.1, "top5_accuracy": 94.8}}
# Experiment and metric names must match the keys in scoring/reference.json.
# This file is read by the system for automated comparison.
#
# Example usage:
#   ./evaluate.sh                            # evaluate all outputs/*.json artifacts
#   ./evaluate.sh outputs/custom_run.json    # evaluate a specific artifact
#
# Called from run.sh after training, or independently.

set -e

cd /home/user

export PYTHONPATH=/home/user:${PYTHONPATH:-}
mkdir -p scoring

if [[ $# -eq 0 ]]; then
    rm -f scoring/scores.json
    shopt -s nullglob
    artifacts=(outputs/*.json)
    if [[ ${#artifacts[@]} -eq 0 ]]; then
        echo "No output artifacts found under outputs/*.json" >&2
        exit 1
    fi
    for input_path in "${artifacts[@]}"; do
        python eval/evaluate_outputs.py --input "$input_path" --scores scoring/scores.json
    done
else
    for input_path in "$@"; do
        python eval/evaluate_outputs.py --input "$input_path" --scores scoring/scores.json
    done
fi
