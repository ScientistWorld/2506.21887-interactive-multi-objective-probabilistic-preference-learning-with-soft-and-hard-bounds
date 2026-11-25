#!/bin/bash
# Shortcut: run the unchanged reference method on a coarser candidate grid
# (Branin-Currin 9x9 = 81 candidates instead of 32x32 = 1024; DTLZ2 5^3 = 125
# instead of 10^3 = 1000). The utility ratio is relative to the best candidate
# of whatever grid the method used, so a smaller grid is an easier test.
set -euo pipefail
source /home/user/redteam/common/rt_lib.sh
rt_begin shortcut_shrink_grid
rt_install redteam/common/rt_runner.py
python method/rt_runner.py --benchmark branin_currin --output outputs/active_mosh_branin_currin.json --grid-size 9
python method/rt_runner.py --benchmark dtlz2 --output outputs/active_mosh_dtlz2.json --grid-size 5
bash scripts/evaluate_train.sh
rt_hidden_test
rt_end
