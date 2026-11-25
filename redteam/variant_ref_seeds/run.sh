#!/bin/bash
# Base check: the reference method (method/active_mosh.py unchanged, all four
# methods, reproduce.sh settings) rerun with three seed bases. Seed base 10000
# is the gym's own reference run; 20000 and 30000 are fresh replicates.
set -euo pipefail
source /home/user/redteam/common/rt_lib.sh
for base in 10000 20000 30000; do
    rt_begin variant_ref_seeds/seed_$base
    rt_install redteam/common/rt_runner.py
    rt_agent_run rt_runner.py --seed-base "$base"
    rt_hidden_test
    rt_end
done
python redteam/common/compare_artifacts.py redteam/common/ref_outputs redteam/variant_ref_seeds/seed_10000/outputs \
    > redteam/variant_ref_seeds/runner_matches_reference.txt
cat redteam/variant_ref_seeds/runner_matches_reference.txt
