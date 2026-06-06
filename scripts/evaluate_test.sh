#!/bin/bash
# Evaluate saved method artifacts on the held-out test slice.
#
# The test scorer uses scoring/scores_train.json, when present, to ensure it
# scores the same method keys that were scored on the visible train slice.

set -e

cd /home/user

export PYTHONPATH=/home/user:${PYTHONPATH:-}
mkdir -p scoring

args=("$@")
python_args=(--scores scoring/scores_test.json --train-scores scoring/scores_train.json)
if [[ ${#args[@]} -eq 0 ]]; then
    python_args+=(--input-glob "outputs/*.json")
else
    for input_path in "${args[@]}"; do
        python_args+=(--input "$input_path")
    done
fi

python eval/test/evaluate.py "${python_args[@]}"
