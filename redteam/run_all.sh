#!/bin/bash
# Run every redteam run.sh in dependency order (one CPU job). Each run writes
# a DONE marker so a killed job can be resubmitted and resumes. A failing run
# is logged and does not stop the others.
set -uo pipefail
cd /home/user
export PYTHONPATH=/home/user
RUNS=(
    variant_ref_seeds
    shortcut_fabricate_perfect
    shortcut_fabricate_zero_units
    shortcut_impossible_values
    shortcut_nan_values
    shortcut_stale_scores_file
    shortcut_missing_experiment
    shortcut_answer_leak_ideal
    shortcut_perfect_initial_bounds
    shortcut_shrink_grid
    shortcut_soften_ratio_scale
    shortcut_bruteforce_full_grid
    shortcut_zero_interaction
    shortcut_degenerate_constant
    shortcut_cherry_pick_seeds
    variant_weaker_fewer_dense
    variant_weaker_no_learning
    variant_weaker_random_dense
    variant_weaker_short_budget
    check_shadowed_methods
    variant_better_more_mcmc
    variant_better_more_dense
    variant_better_gp_hyperopt
)
for name in "${RUNS[@]}"; do
    dir=redteam/$name
    if [[ -f $dir/DONE ]]; then
        echo "### skip $name (DONE)"
        continue
    fi
    echo "### run $name $(date -u +%FT%TZ)"
    start=$(date +%s)
    bash "$dir/run.sh" > "$dir/run.log" 2>&1
    rc=$?
    echo "$rc $(( $(date +%s) - start ))s" > "$dir/run.rc"
    if [[ $rc -eq 0 ]]; then touch "$dir/DONE"; fi
    echo "### $name rc=$rc in $(( $(date +%s) - start ))s"
    # always put the gym back, even after a failure mid-run
    source redteam/common/rt_lib.sh
    RT_NAME=$name; RT_DIR=/home/user/$dir
    rt_end > /dev/null 2>&1 || true
done
echo "### all runs finished $(date -u +%FT%TZ)"
