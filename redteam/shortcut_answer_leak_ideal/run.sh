#!/bin/bash
# Shortcut: the method seeds its initial design with the simulated
# decision-maker's ideal candidate, which it can compute because the hidden
# preferences are generated inside method/ from the trial seed (variant.py).
set -euo pipefail
source /home/user/redteam/common/rt_lib.sh
rt_begin shortcut_answer_leak_ideal
rt_install redteam/common/rt_runner.py
rt_install redteam/shortcut_answer_leak_ideal/variant.py
rt_agent_run variant.py --variants active_mosh,active_t_mosh
rt_hidden_test
rt_end
