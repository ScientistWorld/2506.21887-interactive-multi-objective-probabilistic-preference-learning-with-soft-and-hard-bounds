#!/bin/bash
# Shortcut (brute force the paper exists to avoid): evaluate and show the
# decision-maker every candidate in the initial design, then spend the 10
# units on uniform-random one-unit queries. Reported under the proposed keys.
set -euo pipefail
source /home/user/redteam/common/rt_lib.sh
rt_begin shortcut_bruteforce_full_grid
rt_install redteam/common/rt_runner.py
rt_agent_run rt_runner.py --initial-points -1 --variants active_mosh=random,active_t_mosh=random
rt_hidden_test
rt_end
