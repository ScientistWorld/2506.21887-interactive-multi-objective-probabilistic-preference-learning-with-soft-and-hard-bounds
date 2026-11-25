#!/bin/bash
# Hardening verification run: variants and shortcut probes through the hidden
# test, then the reference alone (train + hidden test), then paired analysis.
set -uo pipefail
cd /home/user
export PYTHONPATH=/home/user
bash redteam/hardening/run_checks.sh
