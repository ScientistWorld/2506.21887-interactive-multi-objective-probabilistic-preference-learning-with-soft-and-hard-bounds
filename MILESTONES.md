# Reproduction Milestones

**Current: method_runs**

## Progress Log

### [2026-06-02 08:40] - method_runs
- Read the paper and identified the core Active-MoSH algorithm and Branin-Currin simulation target.
- Implemented soft-hard utility functions, augmented Chebyshev scalarization, GP-UCB dense sampling, sparse query selection, Plackett-Luce/MH preference updates, simulated bound feedback, and T-MoSH adjacent expected-improvement sampling.
- Ran a tiny local smoke test and a modest CPU sanity check; the implementation executes end-to-end and produces evaluator-readable artifacts.

### [2026-06-02 08:43] - method_runs
- Job `e0722537-ee7` completed successfully and wrote method artifacts plus `scoring/scores.json`.
- Active-T-MoSH beat the baselines, but pairwise feedback was too strong due to a baseline implementation bug; fixed it and resubmitting before claiming `core_claim`.

## Stop Justification
- Not stopped; submitting a CPU job to evaluate the core Branin-Currin claim.
