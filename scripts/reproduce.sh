#!/bin/bash
# Reproduce the paper's simulation study end to end: register the method and
# the baselines as policies, then score them on the public instances
# (scoring/scores.json), the train slice and the hidden test slice.
set -e
cd /home/user
export PYTHONPATH=/home/user
bash scripts/method.sh
bash scripts/baseline.sh
bash scripts/evaluate.sh
bash scripts/evaluate_train.sh
bash scripts/evaluate_test.sh
