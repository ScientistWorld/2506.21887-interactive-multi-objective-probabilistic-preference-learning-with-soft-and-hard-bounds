# Verification Report

## Initial Assessment
The workspace started at `core_claim_plus`. The verified results for Branin-Currin and DTLZ2 justify that milestone: the method artifacts exist, `scores.json` reports the proposed methods above the available baselines on the primary SHF Utility Ratio, and `python validate.py --compare` passes.

## Issues Found
- **Minor:** A pending Four Bar Truss expansion had been added to `reference.json`, target docs, and `scripts/reproduce.sh`, but no completed job or score artifact verified it. This created a phantom target not present in `scores.json`.
- **Minor:** `eval/evaluate_outputs.py` could propagate raw, unnormalized AUC values from old method summaries and did not compute `low_tail_utility_ratio`, even though both metrics have nonzero coefficients in `reference.json`.

## Fixes Applied
- Removed the unverified Four Bar Truss target from active scoring docs and the reproduction script, leaving the final gym aligned with the completed Branin-Currin and DTLZ2 experiments.
- Updated `eval/evaluate_outputs.py` to compute budget-normalized AUC and lower-quartile final utility directly from artifact trial histories, matching the train/test evaluators.
- Regenerated `scoring/scores.json` from the existing verified artifacts so every nonzero scoring metric has reproduced values.
- Confirmed standalone `scripts/evaluate.sh`, train/test method-key alignment, no `shared/` references in committed code paths, and eval/method import separation.

## Final Judgment
The workspace is ready to serve as a research gym for the verified scope. From-scratch agents can use the method-agnostic problem, data, and eval files without seeing the paper method, and improve-mode agents have a working Active-MoSH implementation and reproduced baseline scores.

- Milestone: core_claim_plus
- Ready for gym use: yes
- Confidence: medium
- Key limitation: Verified experiments are scaled finite-grid Branin-Currin and DTLZ2 only; Four Bar Truss, brachytherapy, ablations, and the user study remain unreproduced.
