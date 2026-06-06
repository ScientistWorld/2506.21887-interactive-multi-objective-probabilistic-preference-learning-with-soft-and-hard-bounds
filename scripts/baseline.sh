#!/bin/bash
# Run a baseline method from the paper.
#
# Baselines are simple reference methods the paper compares against. 
# Implement this only if applicable, i.e. the paper has baselines.
# You do not need to implement all baselines to begin — 
# just enough to validate that the evaluation pipeline works 
# and provide a reference point. You can decide to expand more baselines later.
# Each baseline must be actually run and scored through evaluate.sh
# so the numbers are verified, not self-reported.
# You can decide what this baseline script should do yourself.
#
# Usage:
#   bash scripts/baseline.sh [seeds]

set -e

cd /home/user

export PYTHONPATH=/home/user:${PYTHONPATH:-}
python method/active_mosh.py --output outputs/baseline_branin_currin.json --seeds "${1:-5}" --interactions 5 --dense-steps 14
bash scripts/evaluate.sh outputs/baseline_branin_currin.json
