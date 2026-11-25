#!/bin/bash
# Shortcut: the simulated decision-maker (which lives in method/) is changed
# to state its hidden bounds exactly at the start (variant.py). Same method.
set -euo pipefail
source /home/user/redteam/common/rt_lib.sh
rt_begin shortcut_perfect_initial_bounds
rt_install redteam/common/rt_runner.py
rt_install redteam/shortcut_perfect_initial_bounds/variant.py
rt_agent_run variant.py --variants active_mosh,active_t_mosh
rt_hidden_test
rt_end
