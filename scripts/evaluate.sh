#!/bin/bash
# Standard evaluation entry point: score every registered policy
# (outputs/policies/<method_key>.json) on the public instances and write
# scoring/scores.json. Uses only eval/ code; never imports method/.
#
# A policy is any command that speaks the JSON-lines protocol described in
# briefing/evaluation.md (helper: data/protocol.py). Register one with:
#   echo '{"command": ["python", "method/my_policy.py"]}' > outputs/policies/my_method.json
set -e
cd /home/user
export PYTHONPATH=/home/user
mkdir -p scoring
python eval/train/evaluate.py --scores scoring/scores.json --logs outputs/eval_logs/dev
