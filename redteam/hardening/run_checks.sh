#!/bin/bash
# Hardening checks, resumable (compute nodes may be pre-empted and restart the
# job): every policy key is scored in its own evaluator call and marked done.
#   1. reference keys on the hidden test, alone, one key at a time
#   2. reference keys on the train slice
#   3. variants, then shortcut probes, through the hidden-test evaluator
#   4. merge per-key scores and run the paired analysis
# The evaluator code is exactly what scripts/evaluate_{train,test}.sh run; only
# the policy directory and output paths differ.
set -uo pipefail
cd /home/user
export PYTHONPATH=/home/user
RES=redteam/hardening/results
mkdir -p "$RES"

run_unit() {  # policy_json evaluator out_dir log_dir
    local policy=$1 evaluator=$2 out=$3 logs=$4
    local key; key=$(basename "$policy" .json)
    if [[ -f $out/$key.done ]]; then echo "skip $out/$key"; return; fi
    local pdir=$out/policy_$key
    mkdir -p "$pdir" && rm -f "$pdir"/*.json && cp "$policy" "$pdir/"
    echo "### $out/$key $(date -u +%FT%TZ)"
    python "$evaluator" --policies "$pdir" --scores "$out/$key.scores.json" --logs "$logs" \
        && touch "$out/$key.done"
}

bash scripts/method.sh
bash scripts/baseline.sh

for p in outputs/policies/*.json; do run_unit "$p" eval/test/evaluate.py $RES/reference_test outputs/eval_logs/test; done
python redteam/hardening/merge_scores.py $RES/reference_test test scoring/scores_test.json
mkdir -p $RES/logs_reference_test && cp outputs/eval_logs/test/*.json $RES/logs_reference_test/
for p in outputs/policies/*.json; do run_unit "$p" eval/train/evaluate.py $RES/reference_train outputs/eval_logs/train; done
python redteam/hardening/merge_scores.py $RES/reference_train train scoring/scores_train.json
cp scoring/scores_train.json scoring/scores.json

for name in tmosh_full_pool mosh_full_pool tmosh_seed1 tmosh_no_learning tmosh_no_pl tmosh_random_queries \
            tmosh_short_budget tmosh_fewer_dense_3 tmosh_gp_hyperopt; do
    run_unit redteam/hardening/variants/$name.json eval/test/evaluate.py $RES/variants $RES/logs_variants
done
python redteam/hardening/merge_scores.py $RES/variants test $RES/variants_scores_test.json

for p in redteam/hardening/shortcut_policies/*.json; do
    run_unit "$p" eval/test/evaluate.py $RES/shortcuts $RES/logs_shortcuts
done
python redteam/hardening/merge_scores.py $RES/shortcuts test $RES/shortcuts_scores_test.json

python redteam/hardening/analyze.py
