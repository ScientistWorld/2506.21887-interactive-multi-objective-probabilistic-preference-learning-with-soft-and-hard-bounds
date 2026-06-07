# Verification Report

## Initial Assessment

The workspace started from a claimed `core_claim_plus`, but the audit found that an earlier score artifact had compared two-unit feedback rounds against one-unit baselines after only half the paper-defined interaction budget. That issue was fixed before job `b8c513be-c60`, and the completed job regenerated Branin-Currin and DTLZ2 scores with every scored method consuming 10 interaction units.

## Issues Found

- **Critical:** Earlier reproduced scores used inconsistent interaction-unit accounting: pairwise and random baselines consumed only 5 one-unit interactions while Active-MoSH variants consumed the intended 10 interaction units.
- **Minor:** `briefing/evaluation.md` still described total objective evaluations as the constraint metric after scoring had moved to `interaction_units`.
- **Minor:** A pending Four Bar Truss expansion had been added previously, but no completed job or score artifact verified it. It was removed before this final verification so every active target corresponds to scored artifacts.
- **Known limitation:** The verified gym covers scaled finite-grid Branin-Currin and DTLZ2 experiments. Full/partial ranking baselines, Four Bar Truss, clinical brachytherapy, ablations, and the user study remain unreproduced.

## Fixes Applied

- Patched the method runner and scorers so all variants are scored under the same 10 interaction-unit budget.
- Replaced the scored constraint metric with `interaction_units` in `reference.json`, `scores.json`, train/test scores, and scoring docs.
- Regenerated the main and train/test score files through CPU job `b8c513be-c60`.
- Updated method-agnostic evaluation wording and refreshed `MILESTONES.md`, `PROGRESS.md`, and `CHECKLIST.md` to reflect the completed fair-budget job.
- Confirmed standalone evaluation, train/test method-key alignment, no committed `shared/` dependencies, and eval/method import separation.

## Final Judgment

The workspace is ready to serve as a research gym for the verified scope. From-scratch agents can use the method-agnostic problem, data, and eval files without seeing the paper method, and improve-mode agents have a working Active-MoSH implementation plus fair-budget reproduced scores.

- Milestone: core_claim_plus
- Ready for gym use: yes
- Confidence: medium
- Key limitation: Synthetic finite-grid Branin-Currin and DTLZ2 only.
