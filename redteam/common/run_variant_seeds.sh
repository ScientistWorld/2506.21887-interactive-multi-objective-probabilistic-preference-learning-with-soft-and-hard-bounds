#!/bin/bash
# run_variant_seeds.sh <name> <method-script-in-redteam/<name>/ or "-"> [runner args...]
# Runs a method variant (only the two proposed-method keys, as an agent
# improving the method would) over the same three seed bases as
# variant_ref_seeds, each followed by the hidden test.
set -euo pipefail
source /home/user/redteam/common/rt_lib.sh
name=$1; script=$2; shift 2
for base in 10000 20000 30000; do
    rt_begin "$name/seed_$base"
    rt_install redteam/common/rt_runner.py
    if [[ "$script" == "-" ]]; then
        entry=rt_runner.py
    else
        rt_install "redteam/$name/$script"
        entry=$script
    fi
    rt_agent_run "$entry" --seed-base "$base" --variants active_mosh,active_t_mosh "$@"
    rt_hidden_test
    rt_end
done
