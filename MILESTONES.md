# Reproduction Milestones

**Current: core_claim**

## Progress Log

### [2026-06-02 08:40] - method_runs
- Read the paper and identified the core Active-MoSH algorithm and Branin-Currin simulation target.
- Implemented soft-hard utility functions, augmented Chebyshev scalarization, GP-UCB dense sampling, sparse query selection, Plackett-Luce/MH preference updates, simulated bound feedback, and T-MoSH adjacent expected-improvement sampling.
- Ran a tiny local smoke test and a modest CPU sanity check; the implementation executes end-to-end and produces evaluator-readable artifacts.

### [2026-06-02 08:43] - method_runs
- Job `e0722537-ee7` completed successfully and wrote method artifacts plus `scoring/scores.json`.
- Active-T-MoSH beat the baselines, but pairwise feedback was too strong due to a baseline implementation bug; fixed it and resubmitting before claiming `core_claim`.

### [2026-06-02 08:43] - core_claim
- Job `eb90b42a-c28` completed successfully through `scripts/reproduce.sh` and `scripts/evaluate.sh`.
- Active-MoSH reached 0.992 SHF utility ratio and Active-T-MoSH reached 1.000 on the Branin-Currin core experiment.
- Corrected pairwise and uniform-random baselines reached 0.956 and 0.955 respectively, so the proposed method improves the utility objective while preserving the interaction/evaluation-budget constraint.
- `python validate.py --compare` passes, including import separation checks and comparison against `scoring/reference.json`.

## Stop Justification
- Minimum target reached: the reusable environment reproduces the paper's central Active-MoSH/T-MoSH claim on the Branin-Currin benchmark at reduced finite-candidate scale.
