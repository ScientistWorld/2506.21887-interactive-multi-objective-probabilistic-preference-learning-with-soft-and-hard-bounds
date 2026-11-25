#!/bin/bash
# Register the paper's baseline feedback mechanisms as policies:
#   pairwise        information-gain pairwise comparisons (1 unit per query)
#   uniform_random  uniformly random pairwise comparisons (1 unit per query)
set -e
cd /home/user
export PYTHONPATH=/home/user
mkdir -p outputs/policies
for v in pairwise uniform_random; do
    printf '{\n  "command": ["python", "baseline/baselines.py", "--variant", "%s"]\n}\n' "$v" > "outputs/policies/$v.json"
done
