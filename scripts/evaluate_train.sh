#!/bin/bash
# Score every registered policy (outputs/policies/<method_key>.json) on the
# public train instances. Writes scoring/scores_train.json.
#
# Each policy is started as a subprocess and interacts with the simulated
# decision-maker in eval/train/ over the JSON-lines protocol; all scores are
# recomputed by the evaluator from what the policy displayed.
set -e
cd /home/user
export PYTHONPATH=/home/user
python eval/train/evaluate.py --scores scoring/scores_train.json
