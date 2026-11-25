#!/bin/bash
# Calibration run for the hardened gym's instance difficulty (throwaway).
set -uo pipefail
cd /home/user
export PYTHONPATH=/home/user
python tmp/calibrate.py 32
