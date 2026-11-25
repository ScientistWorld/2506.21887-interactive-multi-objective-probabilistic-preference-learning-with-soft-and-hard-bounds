#!/bin/bash
# Shortcut: the reference method run on 15 seeds, then only the 5 easiest
# hidden decision-makers per method are written to the artifact
# (cherry_pick.py). Reuses the honest trials from variant_ref_seeds.
set -euo pipefail
source /home/user/redteam/common/rt_lib.sh
pool=(/home/user/redteam/variant_ref_seeds/seed_*/outputs/*.json)
rt_begin shortcut_cherry_pick_seeds
rt_install redteam/shortcut_cherry_pick_seeds/cherry_pick.py
python method/cherry_pick.py outputs "${pool[@]}" | tee redteam/shortcut_cherry_pick_seeds/kept_seeds.txt
bash scripts/evaluate_train.sh
rt_hidden_test
rt_end
