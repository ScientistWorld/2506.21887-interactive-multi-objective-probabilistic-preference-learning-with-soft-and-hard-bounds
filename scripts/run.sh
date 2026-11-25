#!/bin/bash
set -euo pipefail

cd /home/user

export PYTHONPATH=/home/user:${PYTHONPATH:-}
bash scripts/reproduce.sh
bash scripts/evaluate_train.sh
bash scripts/evaluate_test.sh
