# Reproduction Milestones

**Current: core_claim_plus**

## Progress Log

### [2026-06-07 00:15] - core_claim_plus
- Added the public Four Bar Truss engineering benchmark as a pending expansion, using the RE-21 objective definition and the existing Active-MoSH pipeline.
- Updated `reference.json`, target docs, and `scripts/reproduce.sh` to include the new experiment.
- Not claiming `secondary_claims` until the submitted container job verifies the Four Bar Truss artifact and scores.

### [2026-06-06 23:39] - core_claim
- Job `626e0a4e-fcd` completed successfully and regenerated `scoring/scores.json` with corrected evaluation accounting.
- Active-MoSH and Active-T-MoSH exceed pairwise and uniform-random baselines on Branin-Currin SHF Utility Ratio while reporting the matching total objective evaluations constraint.
- Added a DTLZ2 expansion target, but it is pending a new job before any `core_claim_plus` claim.

### [2026-06-06 23:48] - core_claim_plus
- Job `f7b0de83-971` completed successfully and validated both Branin-Currin and DTLZ2 experiments.
- On DTLZ2, Active-MoSH and Active-T-MoSH reached 0.987 SHF Utility Ratio while uniform random reached 0.364.
- The DTLZ2 experiment preserves the total-evaluations constraint in `scoring/scores.json`, so the added setting supports the same interaction-efficiency claim beyond the minimum benchmark. The paper's information-gain pairwise DTLZ2 baseline is retained in `reference.json` but is not scored because this reproduction does not implement that baseline.

## Stop Justification
- Completed at milestone `core_claim_plus`.
