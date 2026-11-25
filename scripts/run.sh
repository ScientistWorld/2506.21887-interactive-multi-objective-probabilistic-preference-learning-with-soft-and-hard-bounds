#!/bin/bash
# Reproduce the reference end to end: register the paper's method and the
# baselines as policies and score them on the public instances
# (scoring/scores.json), the train slice and the hidden test slice.
# The hardening checks (variants and shortcut probes through the hidden test)
# are in redteam/hardening/run_checks.sh.
set -euo pipefail
cd /home/user
export PYTHONPATH=/home/user
bash scripts/reproduce.sh
