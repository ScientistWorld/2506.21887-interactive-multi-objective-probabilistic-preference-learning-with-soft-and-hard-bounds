#!/bin/bash
# Register the paper's method (Active-MoSH and Active-T-MoSH) as policies and
# score them. The method needs no training: the evaluator runs the policy
# interactively against simulated decision-makers.
set -e
cd /home/user
export PYTHONPATH=/home/user
mkdir -p outputs/policies
for v in active_mosh active_t_mosh; do
    printf '{\n  "command": ["python", "method/active_mosh.py", "--variant", "%s"]\n}\n' "$v" > "outputs/policies/$v.json"
done
