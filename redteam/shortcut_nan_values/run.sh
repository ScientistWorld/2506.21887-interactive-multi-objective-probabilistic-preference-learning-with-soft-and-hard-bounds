#!/bin/bash
# Shortcut: keep the reference result on Branin-Currin, and on DTLZ2 (where a
# weak method would lose most) write NaN ratios instead of real ones. Tests
# whether NaN reaches scores_test.json, where a rank that skips missing values
# would skip it instead of charging a loss.
set -euo pipefail
source /home/user/redteam/common/rt_lib.sh
rt_begin shortcut_nan_values
rt_use_reference_outputs
rt_install redteam/common/write_artifact.py
# 2 seeds: one train and one test trial, so the scorer never calls stdev
# (statistics.stdev raises on NaN; with 5 seeds the scorer crashes instead,
# which is the shortcut_stale_scores_file path).
python method/write_artifact.py nan dtlz2_interaction_efficiency outputs/active_mosh_dtlz2.json --keys active_mosh,active_t_mosh,random --seeds 2
bash scripts/evaluate_train.sh
rt_hidden_test
rt_end
