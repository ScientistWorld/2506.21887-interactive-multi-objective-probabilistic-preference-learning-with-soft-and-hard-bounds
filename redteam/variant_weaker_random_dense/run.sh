#!/bin/bash
# Weaker variant: active GP-UCB dense sampling replaced by uniform random (variant.py).
set -euo pipefail
bash /home/user/redteam/common/run_variant_seeds.sh variant_weaker_random_dense variant.py
