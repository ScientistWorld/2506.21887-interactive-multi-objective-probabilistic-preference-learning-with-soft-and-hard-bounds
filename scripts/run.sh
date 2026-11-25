#!/bin/bash
set -uo pipefail

cd /home/user

export PYTHONPATH=/home/user:${PYTHONPATH:-}
# Red-team audit (temporary; restored to the gym's run.sh afterwards).
bash redteam/run_all.sh
