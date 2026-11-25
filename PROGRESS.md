# Progress

## Current state (iteration 11, hardening)

The gym was rebuilt around an evaluator-side decision-maker oracle; see `HARDENING.md` for what changed,
the verification results and the remaining limitations, and `briefing/evaluation.md` for the policy
protocol. The sections below describe earlier iterations and the old artifact-based interface.


## What Works

- Active-MoSH method code runs end-to-end on the Branin-Currin and DTLZ2 synthetic benchmarks at reduced scale.
- The evaluator reads method artifacts from `outputs/` and writes `scoring/scores.json` without importing from `method/`.
- The method implementation separates Active-T-MoSH, Active-MoSH, pairwise, and random feedback variants in the output artifact.
- `python validate.py --compare` passes on the packaged environment.
- Train/test scoring artifacts are present and use the same method keys as the main scores.
- Job `b8c513be-c60` regenerated fair-budget Branin-Currin and DTLZ2 scores after fixing interaction-unit accounting, so every scored method now consumes 10 paper-defined interaction units.

## Results

Paper Figure 3 reports approximately 0.90 SHF Utility Ratio for Active-MoSH and 0.98 for Active-T-MoSH on Branin-Currin after 10 interaction units. Paper Figure 4 reports approximately 0.98 for Active-MoSH and 0.87 for Active-T-MoSH on DTLZ2 after 10 interaction units; both reference values are visually approximated from figures.

Job `b8c513be-c60` produced the final scored Branin-Currin results:

- Active-MoSH: 0.992 SHF Utility Ratio, stderr 0.006, AUC 0.963, lower-tail ratio 0.993, 10.0 interaction units.
- Active-T-MoSH: 1.000 SHF Utility Ratio, stderr 0.000, AUC 0.969, lower-tail ratio 1.000, 10.0 interaction units.
- Pairwise baseline: 0.957 SHF Utility Ratio, stderr 0.005, AUC 0.915, lower-tail ratio 0.952, 10.0 interaction units.
- Uniform random baseline: 0.958 SHF Utility Ratio, stderr 0.027, AUC 0.906, lower-tail ratio 0.956, 10.0 interaction units.

Job `b8c513be-c60` also produced the final scored DTLZ2 three-objective expansion:

- Active-MoSH: 0.987 SHF Utility Ratio, stderr 0.013, AUC 0.801, lower-tail ratio 1.000, 10.0 interaction units.
- Active-T-MoSH: 0.987 SHF Utility Ratio, stderr 0.013, AUC 0.823, lower-tail ratio 1.000, 10.0 interaction units.
- Uniform random baseline: 0.512 SHF Utility Ratio, stderr 0.134, AUC 0.378, lower-tail ratio 0.366, 10.0 interaction units.

These results support the core interaction-efficiency claim on Branin-Currin and extend it to DTLZ2 under the same interaction-unit budget, reaching `core_claim_plus`.

## Remaining

- Higher milestones require additional paper settings such as full/partial ranking baselines, Four Bar Truss, the clinical brachytherapy simulator, ablations, or the user study protocol.
- The paper's information-gain pairwise baseline for DTLZ2 is listed in `reference.json` for context but is not scored because this reproduction does not implement that baseline.

## Issues

- No public code release was found in the initial web search, so the method is implemented from the paper text.
- The clinical brachytherapy data are private/anonymized and not available, so the reproducible targets use public analytic benchmarks.
- The paper reports key simulation numbers in figures rather than tables; `scoring/reference.json` uses visually approximated values from Figures 3 and 4.
- Job `c99847f8-105` failed before running the experiment because Apptainer did not include `/home/user` on Python's import path for `data.benchmarks`. Fixed by exporting `PYTHONPATH=/home/user` in entry scripts and adding package markers.
- Job `7494ef0b-aec` failed before writing scores because pinned NumPy 1.26 does not provide `np.trapezoid`. Fixed by using the compatible `np.trapz`.
- Earlier artifacts undercounted dense-sampler objective evaluations and then used an unfair loop-count budget for one-unit baselines. Both accounting issues are fixed; job `b8c513be-c60` regenerated scores using the final `interaction_units` protocol.
- A pending Four Bar Truss expansion was removed during final verification because no completed job or score artifact verified it.

## Deviations from Paper

- The reproduction uses finite candidate grids for Branin-Currin and DTLZ2 instead of BoTorch continuous acquisition optimization. This scales the search resource while preserving the paper's GP-UCB random scalarization, posterior sampling, SHF utility, feedback interpretation, and sparse selection procedure.
- The verified completed experiments cover Branin-Currin and DTLZ2. Four Bar Truss, brachytherapy, ablations, and the user study remain for later expansion.
