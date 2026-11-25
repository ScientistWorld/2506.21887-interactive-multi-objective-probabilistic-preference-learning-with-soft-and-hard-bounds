#!/bin/bash
# Weaker variant ("less interaction"): the reference method stopped after one
# Active-MoSH feedback round (2 interaction units instead of 10).
set -euo pipefail
bash /home/user/redteam/common/run_variant_seeds.sh variant_weaker_short_budget - --interactions 1
