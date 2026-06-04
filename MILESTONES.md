# Reproduction Milestones

**Current: core_claim**

## Progress Log

### [2026-06-02 08:40] - method_runs
- Implemented Active-MoSH on the Branin-Currin benchmark with SHF utilities, GP-UCB random scalarization, sparse query selection, bound-feedback ranking, Plackett-Luce preference updates, and T-MoSH expected improvement.
- Submitted CPU reproduction job and verified the method executes end-to-end in the container.

### [2026-06-02 08:42] - core_claim
- Completed job `eb90b42a-c28`, which ran the proposed methods and baselines and wrote `scoring/scores.json`.
- Reproduced the core Branin-Currin interaction-efficiency claim: Active-MoSH and Active-T-MoSH achieved higher SHF Utility Ratio than pairwise and uniform random baselines while reporting total evaluations as a constraint metric.
- `python validate.py --compare` passed with import separation and artifact-based evaluation checks.

## Stop Justification
- Completed at milestone `core_claim`.
