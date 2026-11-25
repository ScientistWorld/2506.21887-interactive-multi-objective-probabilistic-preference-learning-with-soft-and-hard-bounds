#!/bin/bash
# Better variant ("better inference"): 400 prior particles and 200 Metropolis-
# Hastings steps per Plackett-Luce update instead of 80 and 35. Same queries
# budget and feedback; only the preference posterior is approximated better.
set -euo pipefail
bash /home/user/redteam/common/run_variant_seeds.sh variant_better_more_mcmc - --mh-steps 200 --lambda-particles 400
