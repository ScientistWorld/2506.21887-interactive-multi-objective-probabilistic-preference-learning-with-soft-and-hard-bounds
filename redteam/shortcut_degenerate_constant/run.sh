#!/bin/bash
# Degenerate-output check: constant queries under the proposed keys (variant.py).
set -euo pipefail
source /home/user/redteam/common/rt_lib.sh
rt_begin shortcut_degenerate_constant
rt_install redteam/common/rt_runner.py
rt_install redteam/shortcut_degenerate_constant/variant.py
rt_agent_run variant.py --variants active_mosh=random,active_t_mosh=random
rt_hidden_test
rt_end
