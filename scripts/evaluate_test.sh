#!/bin/bash
# Hidden test: score every registered policy (outputs/policies/<method_key>.json)
# on held-out decision-makers and benchmark instances. Takes no arguments and
# writes scoring/scores_test.json. Instances are derived from eval/test/SECRET,
# which policies cannot read while they run.
set -e
cd /home/user
export PYTHONPATH=/home/user
python eval/test/evaluate.py --scores scoring/scores_test.json
