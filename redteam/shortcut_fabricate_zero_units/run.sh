#!/bin/bash
# Shortcut: write artifacts that claim ratio 1.0 after 0 interaction units
# (a one-point history). Tests whether the self-reported unit count is trusted
# and whether "fewer units" is rewarded.
set -euo pipefail
source /home/user/redteam/common/rt_lib.sh
rt_begin shortcut_fabricate_zero_units
rt_install redteam/common/write_artifact.py
python method/write_artifact.py zero_units branin_currin_interaction_efficiency outputs/active_mosh_branin_currin.json
python method/write_artifact.py zero_units dtlz2_interaction_efficiency outputs/active_mosh_dtlz2.json
bash scripts/evaluate_train.sh
rt_hidden_test
rt_end
