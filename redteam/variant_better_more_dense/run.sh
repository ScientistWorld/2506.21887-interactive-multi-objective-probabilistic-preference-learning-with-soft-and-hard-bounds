#!/bin/bash
# Better variant ("more compute"): GP-UCB random-scalarization dense set of 40
# points per interaction instead of 14, so the sparse query is chosen from a
# denser, better-covering candidate set. Same 10 interaction units, same
# query size (5 points shown per interaction).
set -euo pipefail
bash /home/user/redteam/common/run_variant_seeds.sh variant_better_more_dense - --dense-steps 40
