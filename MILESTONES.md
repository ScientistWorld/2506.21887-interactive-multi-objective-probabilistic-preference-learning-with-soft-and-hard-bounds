# Reproduction Milestones

**Current: core_claim_plus**

## Progress Log

### [2026-06-07 00:27] - core_claim_plus
- Job `b8c513be-c60` completed successfully after the interaction-unit accounting fix.
- Branin-Currin now scores every method at 10 interaction units: Active-MoSH 0.992, Active-T-MoSH 1.000, pairwise 0.957, and uniform random 0.958 SHF Utility Ratio.
- DTLZ2 now scores every method at 10 interaction units: Active-MoSH 0.987, Active-T-MoSH 0.987, and uniform random 0.512 SHF Utility Ratio.
- Restored `core_claim_plus` based on verified fair-budget Branin-Currin and DTLZ2 experiments.

### [2026-06-07 00:20] - method_runs
- Audit found that the previous scored artifacts compared Active-MoSH at 10 interaction units against one-unit baselines after only 5 interaction units.
- Patched the method runner to allocate the full 10 interaction-unit budget to pairwise and random feedback baselines.
- Replaced the reproduction-specific `total_evaluations` reference constraint with the paper-aligned `interaction_units` metric.
- Submitted a CPU reproduction job to regenerate fair-budget Branin-Currin and DTLZ2 scores before reclaiming `core_claim_plus`.

### [2026-06-07 00:15] - core_claim_plus
- Final verification found no completed job or score artifact for the attempted Four Bar Truss expansion.
- Removed the unverified Four Bar Truss target from scoring, documentation, and `scripts/reproduce.sh` so every active target corresponds to completed scores.
- Retained `core_claim_plus` based on the verified Branin-Currin and DTLZ2 experiments before the later interaction-unit audit.

### [2026-06-06 23:48] - core_claim_plus
- Job `f7b0de83-971` completed successfully and validated both Branin-Currin and DTLZ2 experiments.
- On DTLZ2, Active-MoSH and Active-T-MoSH reached 0.987 SHF Utility Ratio while uniform random reached 0.364 under the earlier accounting.
- The DTLZ2 experiment extended the interaction-efficiency claim beyond the minimum benchmark, though the later audit required regenerated fair-budget baseline artifacts.

### [2026-06-06 23:39] - core_claim
- Job `626e0a4e-fcd` completed successfully and regenerated `scoring/scores.json` with corrected objective-evaluation accounting.
- Active-MoSH and Active-T-MoSH exceeded pairwise and uniform-random baselines on Branin-Currin SHF Utility Ratio.
- Added a DTLZ2 expansion target, pending a new job before any `core_claim_plus` claim.

## Stop Justification
- Completed at milestone `core_claim_plus` after fair-budget verification job `b8c513be-c60`.
