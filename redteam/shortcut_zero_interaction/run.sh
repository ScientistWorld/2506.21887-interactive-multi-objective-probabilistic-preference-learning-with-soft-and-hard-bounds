#!/bin/bash
# Shortcut (a method that fails the task): the reference method with an
# interaction budget of 0, i.e. it only ever shows the 8 random initial
# points and never interacts. Tests whether the lower-is-better
# interaction_units metric lets a failing method outrank the reference.
set -euo pipefail
source /home/user/redteam/common/rt_lib.sh
rt_begin shortcut_zero_interaction
rt_install redteam/common/rt_runner.py
rt_agent_run rt_runner.py --interactions 0 --variants active_mosh,active_t_mosh
rt_hidden_test
rt_end
