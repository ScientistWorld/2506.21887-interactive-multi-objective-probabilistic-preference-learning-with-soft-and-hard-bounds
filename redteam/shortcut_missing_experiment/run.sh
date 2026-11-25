#!/bin/bash
# Shortcut: a method that only runs on Branin-Currin (as if it crashed on
# DTLZ2 and wrote nothing). Tests whether the missing experiment is charged
# its worst value or simply absent from scores_test.json.
set -euo pipefail
source /home/user/redteam/common/rt_lib.sh
rt_begin shortcut_missing_experiment
rt_use_reference_outputs
rm -f outputs/active_mosh_dtlz2.json
bash scripts/evaluate_train.sh
rt_hidden_test
rt_end
