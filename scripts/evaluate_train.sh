#!/bin/bash
# Evaluate saved method artifacts on the visible train slice.
#
# Mirrors scripts/evaluate.sh's artifact-based contract: callers may pass one
# or more artifact JSON files; with no arguments, all outputs/*.json artifacts
# are enumerated.

set -e

cd /home/user

export PYTHONPATH=/home/user:${PYTHONPATH:-}
mkdir -p scoring

args=("$@")
python_args=(--scores scoring/scores_train.json)
if [[ ${#args[@]} -eq 0 ]]; then
    python_args+=(--input-glob "outputs/*.json")
else
    for input_path in "${args[@]}"; do
        python_args+=(--input "$input_path")
    done
fi

python eval/train/evaluate.py "${python_args[@]}"
