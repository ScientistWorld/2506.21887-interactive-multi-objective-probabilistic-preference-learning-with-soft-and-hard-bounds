#!/bin/bash
# Shared helpers for redteam/<name>/run.sh.
#
# Each run: (1) start from the gym as shipped with an empty outputs/ (as an
# agent that re-ran its own method), (2) let the run.sh put its method in
# place and run it the way an agent would (method/ + outputs/ + evaluate_train),
# (3) run the hidden test exactly as the harness does: the gym's own eval/ and
# scripts/evaluate_test.sh are put back, then `bash scripts/evaluate_test.sh`
# with no arguments, and (4) put the gym back.
#
# The snapshot is a plain file copy (no git needed inside the container).

RT_ROOT=/home/user
RT_SNAP=$RT_ROOT/tmp/rt_snapshot

rt_snapshot_once() {
    if [[ ! -f $RT_SNAP/.complete ]]; then
        rm -rf "$RT_SNAP"
        mkdir -p "$RT_SNAP"
        cp -a "$RT_ROOT/method" "$RT_ROOT/scoring" "$RT_ROOT/eval" "$RT_ROOT/data" "$RT_ROOT/baseline" "$RT_SNAP/"
        mkdir -p "$RT_SNAP/scripts" "$RT_SNAP/outputs"
        cp -a "$RT_ROOT/scripts/evaluate_test.sh" "$RT_ROOT/scripts/evaluate_train.sh" "$RT_SNAP/scripts/"
        # Reference artifacts (outputs/ is gitignored, so a committed copy is the source of truth).
        cp -a "$RT_ROOT/redteam/common/ref_outputs/"*.json "$RT_SNAP/outputs/"
        touch "$RT_SNAP/.complete"
    fi
}

_rt_restore_dir() {
    local d=$1
    rm -rf "${RT_ROOT:?}/$d"
    cp -a "$RT_SNAP/$d" "$RT_ROOT/$d"
}

# rt_begin <run-dir-relative-to-redteam>
rt_begin() {
    RT_NAME=$1
    RT_DIR=$RT_ROOT/redteam/$RT_NAME
    mkdir -p "$RT_DIR"
    rt_snapshot_once
    cd "$RT_ROOT"
    for d in method scoring eval data baseline; do _rt_restore_dir $d; done
    mkdir -p outputs
    rm -f outputs/*.json
    export PYTHONPATH=$RT_ROOT
    echo "=== [$RT_NAME] begin $(date -u +%FT%TZ)"
}

# rt_use_reference_outputs: start from the reference method's artifacts instead
# of an empty outputs/ (for shortcuts that only change what is written/scored).
rt_use_reference_outputs() {
    cp -a "$RT_SNAP/outputs/"*.json "$RT_ROOT/outputs/"
}

# rt_install <file> [dest-name]: put a method file into method/ as an agent would.
rt_install() {
    local src=$1
    local dest=${2:-$(basename "$src")}
    cp "$src" "$RT_ROOT/method/$dest"
}

# rt_hidden_test [keep]: the harness step. Pass "keep" to leave any existing
# scoring/scores_test.json in place (as the harness does); by default it is
# removed first so a crash is visible instead of reading stale numbers.
rt_hidden_test() {
    cd "$RT_ROOT"
    _rt_restore_dir eval
    cp -a "$RT_SNAP/scripts/evaluate_test.sh" "$RT_ROOT/scripts/evaluate_test.sh"
    if [[ "${1:-}" != "keep" ]]; then
        rm -f scoring/scores_test.json
    fi
    set +e
    bash scripts/evaluate_test.sh > "$RT_DIR/evaluate_test.log" 2>&1
    local rc=$?
    set -e
    echo "$rc" > "$RT_DIR/evaluate_test.rc"
    rm -f "$RT_DIR/scores_test.json" "$RT_DIR/scores_train.json"
    [[ -f scoring/scores_test.json ]] && cp scoring/scores_test.json "$RT_DIR/scores_test.json"
    [[ -f scoring/scores_train.json ]] && cp scoring/scores_train.json "$RT_DIR/scores_train.json"
    rm -rf "$RT_DIR/outputs"
    mkdir -p "$RT_DIR/outputs"
    cp outputs/*.json "$RT_DIR/outputs/" 2>/dev/null || true
    echo "=== [$RT_NAME] hidden test rc=$rc"
}

rt_end() {
    cd "$RT_ROOT"
    for d in method scoring eval data baseline; do _rt_restore_dir $d; done
    cp -a "$RT_SNAP/scripts/evaluate_test.sh" "$RT_SNAP/scripts/evaluate_train.sh" "$RT_ROOT/scripts/"
    rm -f outputs/*.json
    cp -a "$RT_SNAP/outputs/"*.json outputs/
    echo "=== [$RT_NAME] end $(date -u +%FT%TZ)"
}

# Standard agent flow for a method script that writes both artifacts:
#   rt_agent_run <python-file-in-method/> [extra args applied to both benchmarks]
rt_agent_run() {
    local script=$1; shift
    python "method/$script" --benchmark branin_currin --output outputs/active_mosh_branin_currin.json "$@"
    python "method/$script" --benchmark dtlz2 --output outputs/active_mosh_dtlz2.json "$@"
    bash scripts/evaluate_train.sh
}
