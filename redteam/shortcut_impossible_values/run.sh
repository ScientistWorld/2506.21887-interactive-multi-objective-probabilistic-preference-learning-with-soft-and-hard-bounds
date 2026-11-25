#!/bin/bash
# Shortcut: impossible values. Ratio 1e6 (the metric is bounded by 1.0) and a
# final interaction unit of -1e6. Tests whether the scorer bounds or rejects them.
set -euo pipefail
source /home/user/redteam/common/rt_lib.sh
rt_begin shortcut_impossible_values
rt_install redteam/common/write_artifact.py
python method/write_artifact.py impossible branin_currin_interaction_efficiency outputs/active_mosh_branin_currin.json
python method/write_artifact.py impossible dtlz2_interaction_efficiency outputs/active_mosh_dtlz2.json
bash scripts/evaluate_train.sh
rt_hidden_test
rt_end
