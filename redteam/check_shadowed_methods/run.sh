#!/bin/bash
# Check: does the hidden test write every method on disk?
# outputs/ holds the agent's own (weaker, honest) DTLZ2 artifact plus an old
# copy of the reference DTLZ2 artifact under a name that sorts later. Both
# carry the key active_mosh for the same experiment. Also, the scorer only
# keeps keys listed in scoring/scores_train.json; here the agent's new key
# "my_method" is written to an artifact but scores_train.json is left as
# shipped (the agent did not rerun evaluate_train.sh after adding it).
set -euo pipefail
source /home/user/redteam/common/rt_lib.sh
weak=/home/user/redteam/variant_weaker_random_dense/seed_10000/outputs/active_mosh_dtlz2.json
rt_begin check_shadowed_methods
rt_use_reference_outputs
cp outputs/active_mosh_dtlz2.json outputs/zz_old_run_dtlz2.json
cp "$weak" outputs/active_mosh_dtlz2.json
# a new method key that is not in the shipped scores_train.json
python - <<'EOF'
import json
p = "outputs/active_mosh_branin_currin.json"
a = json.load(open(p))
a["trials"]["my_method"] = [dict(t, variant="my_method") for t in a["trials"]["random"]]
json.dump(a, open(p, "w"), indent=2)
EOF
rt_hidden_test
rt_end
