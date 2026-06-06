#!/bin/bash
# Run the paper's proposed method.
#
# This script trains/runs the paper's method using code in method/.
#
# Usage:
#   bash scripts/method.sh

set -e

cd /home/user

export PYTHONPATH=/home/user:${PYTHONPATH:-}
OUTPUT_PATH="outputs/active_mosh_branin_currin.json"
args=("$@")
for ((i=0; i<${#args[@]}; i++)); do
    if [[ "${args[$i]}" == "--output" && $((i + 1)) -lt ${#args[@]} ]]; then
        OUTPUT_PATH="${args[$((i + 1))]}"
    elif [[ "${args[$i]}" == --output=* ]]; then
        OUTPUT_PATH="${args[$i]#--output=}"
    fi
done

python method/active_mosh.py "$@"
bash scripts/evaluate.sh "$OUTPUT_PATH"
