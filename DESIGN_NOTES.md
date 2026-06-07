# Train/Test Evaluation Design Notes

## Checks Performed

- Read `scripts/evaluate_train.sh` and `scripts/evaluate_test.sh` side by side. The train script invokes `eval/train/evaluate.py` and writes `scoring/scores_train.json`; the test script invokes `eval/test/evaluate.py` and writes `scoring/scores_test.json`.
- Checked the evaluators for cross-imports. The train and test slices duplicate their small scoring helpers and do not import from each other or from `method/`.
- Checked that the evaluators score saved method artifacts under `outputs/*.json` rather than regenerating the optimization benchmark inline.
- Grepped for forbidden paper-agreement metric names in the eval split and `scoring/reference.json`; none were added.
- Confirmed no `scoring/scores_train.json` or `scoring/scores_test.json` stubs are present.
- Ran `bash -n` on both split scripts. `jq` is not installed on this node, so JSON validation was limited to direct inspection.

## Changes Made

- Replaced the obvious even/odd trial split with deterministic hash-based trial selection.
  - Train now scores a visible 40 percent hash slice per experiment/method.
  - Test excludes the visible train keys, then scores a held-out hash-ranked subset of the remainder.
- Tightened metric computation so split evaluators recompute final utility and AUC from each trial's `history` instead of trusting the artifact's precomputed `summaries` or `auc` field.
- Changed `auc_utility_ratio` to budget-normalized AUC over the fixed interaction budget. This makes early-progress scoring comparable across methods whose histories stop at different interaction units.
- Added `low_tail_utility_ratio` to both experiments. This rewards methods that are robust across hard seeds and makes it harder to improve the mean by sacrificing a subset of trials.
- Added required `higher_is_better`, `coefficient`, and `description` fields for every scored metric in `scoring/reference.json`.
- Increased the AUC coefficient from `0.1` to `0.35` because early convergence is central to the paper's interaction-efficiency claim and is harder to game jointly with final utility and evaluation count.

## Runtime Concerns for Next Iteration

- The scorer still relies on method-provided trial histories and `total_evaluations`. It no longer trusts artifact summaries, but a malicious method could fabricate internally consistent histories unless a later runner adds stronger artifact provenance or raw selected-point records.
- Existing artifacts appear to use only five seeds per method, so each split will be small. This is acceptable for a lightweight gym pass, but future runners should watch variance and consider increasing seed count if runtime allows.
- Branin-Currin final utility may saturate for strong methods. The normalized AUC and low-tail metrics were added to preserve separation when final utility is near 1.0.
- If a future method emits only one trial for a method/experiment, the held-out test slice will have no non-train trial to score and should fail rather than silently report an overfit number.
