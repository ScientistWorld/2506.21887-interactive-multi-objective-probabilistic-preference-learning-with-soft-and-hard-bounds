#!/bin/bash
# Better variant ("stronger model"): GP kernel hyperparameters fitted by
# marginal likelihood (see variant.py).
set -euo pipefail
bash /home/user/redteam/common/run_variant_seeds.sh variant_better_gp_hyperopt variant.py
