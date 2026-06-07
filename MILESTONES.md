# Reproduction Milestones

**Current: method_runs**

## Progress Log

### [2026-06-07 00:45] - method_runs
- Audit found that the previous scored artifacts compared Active-MoSH at 10 interaction units against one-unit baselines after only 5 interaction units.
- Patched the method runner to allocate the full 10 interaction-unit budget to pairwise and random feedback baselines.
- Replaced the reproduction-specific `total_evaluations` reference constraint with the paper-aligned `interaction_units` metric.
- Submitted a CPU reproduction job to regenerate fair-budget Branin-Currin and DTLZ2 scores before reclaiming `core_claim` or `core_claim_plus`.

### [2026-06-07 00:30] - core_claim_plus
- Final verification found no completed job or score artifact for the attempted Four Bar Truss expansion.
- Removed the unverified Four Bar Truss target from scoring, documentation, and `scripts/reproduce.sh` so every active target corresponds to completed scores.
- Retained `core_claim_plus` based on the verified Branin-Currin and DTLZ2 experiments.

### [2026-06-07 00:15] - core_claim_plus
- Attempted to add the public Four Bar Truss engineering benchmark as a pending expansion.
- This expansion was not verified by a completed job and is not part of the final scored gym.

### [2026-06-06 23:39] - core_claim
- Job `626e0a4e-fcd` completed successfully and regenerated `scoring/scores.json` with corrected evaluation accounting.
- Active-MoSH and Active-T-MoSH exceed pairwise and uniform-random baselines on Branin-Currin SHF Utility Ratio while reporting the matching total objective evaluations constraint.
- Added a DTLZ2 expansion target, but it is pending a new job before any `core_claim_plus` claim.

### [2026-06-06 23:48] - core_claim_plus
- Job `f7b0de83-971` completed successfully and validated both Branin-Currin and DTLZ2 experiments.
- On DTLZ2, Active-MoSH and Active-T-MoSH reached 0.987 SHF Utility Ratio while uniform random reached 0.364.
- The DTLZ2 experiment preserves the total-evaluations constraint in `scoring/scores.json`, so the added setting supports the same interaction-efficiency claim beyond the minimum benchmark. The paper's information-gain pairwise DTLZ2 baseline is retained in `reference.json` but is not scored because this reproduction does not implement that baseline.

## Stop Justification
- Pending fair-budget verification job; no stop condition yet.
