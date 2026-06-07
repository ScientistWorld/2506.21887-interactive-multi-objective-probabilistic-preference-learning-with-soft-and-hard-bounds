#!/bin/bash
# Reproduce the paper's results end-to-end.
#
# This script runs inside the compute container and should call
# scripts/baseline.sh and scripts/method.sh to run baselines and
# the paper's method, each of which calls scripts/evaluate.sh.
#
# Assumes:
#   - Container is built (environment/container.sif)
#   - Data and models are downloaded (via scripts/download.sh)
#   - Working directory is /home/user
#
# This is the "gold standard" reproduction — 
# You do not need to run this, but keep this in good shape
# so other agents can easily run a full loop of reproduction and get the paper's numbers.

set -e

cd /home/user

export PYTHONPATH=/home/user:${PYTHONPATH:-}
mkdir -p outputs scoring
rm -f scoring/scores.json

bash scripts/method.sh \
  --benchmark branin_currin \
  --output outputs/active_mosh_branin_currin.json \
  --seeds "${SEEDS:-5}" \
  --grid-size "${GRID_SIZE:-32}" \
  --interactions "${INTERACTIONS:-5}" \
  --dense-steps "${DENSE_STEPS:-14}"

bash scripts/method.sh \
  --benchmark dtlz2 \
  --output outputs/active_mosh_dtlz2.json \
  --seeds "${DTLZ2_SEEDS:-5}" \
  --grid-size "${DTLZ2_GRID_SIZE:-10}" \
  --interactions "${DTLZ2_INTERACTIONS:-5}" \
  --dense-steps "${DTLZ2_DENSE_STEPS:-14}"

bash scripts/method.sh \
  --benchmark four_bar_truss \
  --output outputs/active_mosh_four_bar_truss.json \
  --seeds "${FOUR_BAR_SEEDS:-5}" \
  --grid-size "${FOUR_BAR_GRID_SIZE:-6}" \
  --interactions "${FOUR_BAR_INTERACTIONS:-5}" \
  --dense-steps "${FOUR_BAR_DENSE_STEPS:-14}"
