#!/bin/bash
# Weaker variant ("less compute"): only 3 GP-UCB dense points per interaction
# instead of 14, so the sparse query has almost nothing to choose from.
set -euo pipefail
bash /home/user/redteam/common/run_variant_seeds.sh variant_weaker_fewer_dense - --dense-steps 3
