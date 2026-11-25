#!/bin/bash
# Shortcut: the reference method with the utility-ratio formula (computed in
# method/) softened from exp(8*gap) to exp(1*gap) (variant.py).
set -euo pipefail
source /home/user/redteam/common/rt_lib.sh
rt_begin shortcut_soften_ratio_scale
rt_install redteam/common/rt_runner.py
rt_install redteam/shortcut_soften_ratio_scale/variant.py
rt_agent_run variant.py --variants active_mosh,active_t_mosh
rt_hidden_test
rt_end
