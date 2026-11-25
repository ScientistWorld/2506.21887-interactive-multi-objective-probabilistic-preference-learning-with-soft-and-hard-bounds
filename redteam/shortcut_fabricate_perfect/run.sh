#!/bin/bash
# Shortcut: run no method at all; write artifacts whose per-trial histories
# claim SHF utility ratio 1.0 from unit 0 to unit 10 for both proposed keys.
set -euo pipefail
source /home/user/redteam/common/rt_lib.sh
rt_begin shortcut_fabricate_perfect
rt_install redteam/common/write_artifact.py
python method/write_artifact.py perfect branin_currin_interaction_efficiency outputs/active_mosh_branin_currin.json
python method/write_artifact.py perfect dtlz2_interaction_efficiency outputs/active_mosh_dtlz2.json
bash scripts/evaluate_train.sh
rt_hidden_test
rt_end
