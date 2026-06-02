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
python method/active_mosh.py "$@"
bash scripts/evaluate.sh outputs/active_mosh_branin_currin.json
