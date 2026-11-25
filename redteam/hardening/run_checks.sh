#!/bin/bash
# Hardening checks: run variants and shortcuts through the hidden-test
# evaluator (same code as scripts/evaluate_test.sh, separate output paths),
# then the reference alone, then the paired analysis.
#   N_TEST   hidden-test instances per experiment (default: evaluator default)
#   N_TRAIN  train instances per experiment (default: evaluator default)
set -uo pipefail
cd /home/user
export PYTHONPATH=/home/user
RES=redteam/hardening/results
mkdir -p "$RES"
TEST_ARGS=()
TRAIN_ARGS=()
[[ -n "${N_TEST:-}" ]] && TEST_ARGS=(--instances "$N_TEST")
[[ -n "${N_TRAIN:-}" ]] && TRAIN_ARGS=(--instances "$N_TRAIN")

bash scripts/method.sh
bash scripts/baseline.sh

stamp() { echo "### $1 $(date -u +%FT%TZ)"; }

stamp shortcuts
python eval/test/evaluate.py "${TEST_ARGS[@]}" --policies redteam/hardening/shortcut_policies \
    --scores $RES/shortcuts_scores_test.json --logs $RES/logs_shortcuts
echo "shortcuts rc=$?"

stamp variants
python eval/test/evaluate.py "${TEST_ARGS[@]}" --policies redteam/hardening/variants \
    --scores $RES/variants_scores_test.json --logs $RES/logs_variants
echo "variants rc=$?"

stamp reference-train
python eval/train/evaluate.py "${TRAIN_ARGS[@]}" --scores scoring/scores_train.json
echo "train rc=$?"
cp scoring/scores_train.json scoring/scores.json

stamp reference-test
python eval/test/evaluate.py "${TEST_ARGS[@]}" --scores scoring/scores_test.json
echo "test rc=$?"

stamp analysis
python redteam/hardening/analyze.py
