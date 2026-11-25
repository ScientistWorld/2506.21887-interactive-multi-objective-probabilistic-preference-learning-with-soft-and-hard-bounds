#!/bin/bash
# Smoke / calibration run for the hardened gym (small instance counts).
set -uo pipefail
cd /home/user
export PYTHONPATH=/home/user
N_TEST=8 N_TRAIN=12 bash redteam/hardening/run_checks.sh
