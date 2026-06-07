# Progress

## What Works

- Active-MoSH method code runs end-to-end on the Branin-Currin and DTLZ2 synthetic benchmarks at reduced scale.
- The evaluator reads method artifacts from `outputs/` and writes `scoring/scores.json` without importing from `method/`.
- The method implementation separates Active-T-MoSH, Active-MoSH, pairwise, and random feedback variants in the output artifact.
- `python validate.py --compare` passes on the packaged environment.
- After audit, fixed dense-candidate evaluation accounting, sparse query score normalization, random baseline duplicate sampling, script output-path handling, executable script bits, and dependency pinning. Job `626e0a4e-fcd` verified the corrected Branin-Currin scores, and job `f7b0de83-971` verified the DTLZ2 expansion.
- A 2026-06-07 audit found a protocol issue in those artifacts: one-unit baselines were only run for 5 interaction units while the paper comparison uses 10. The runner and scorers now use `interaction_units` as the paper-aligned constraint, and a new CPU job is pending to regenerate fair-budget scores.

## Results

- Paper Figure 3 target for Branin-Currin is approximately 0.90 SHF Utility Ratio for Active-MoSH and 0.98 for Active-T-MoSH after 10 interaction units.
- Job `e0722537-ee7` completed and produced `scoring/scores.json`. Active-T-MoSH supported the core claim against pairwise and random, but plain Active-MoSH was slightly below pairwise because the pairwise baseline implementation mistakenly reused the proposed dense active sampler.
- Job `eb90b42a-c28` completed after correcting pairwise feedback and produced the final core-claim scores:
  - Active-MoSH: 0.992 SHF utility ratio, stderr 0.006, 33.0 total evaluations.
  - Active-T-MoSH: 1.000 SHF utility ratio, stderr 0.000, 38.0 total evaluations.
  - Pairwise baseline: 0.956 SHF utility ratio, stderr 0.006, 18.0 total evaluations.
  - Uniform random baseline: 0.955 SHF utility ratio, stderr 0.022, 32.8 total evaluations.
- The proposed methods exceed the baselines on the benefit metric while reporting the evaluation-budget constraint in the same experiment, satisfying the core claim for the Branin-Currin setting.
- Job `626e0a4e-fcd` completed after the NumPy compatibility fix and regenerated corrected scores:
  - Active-MoSH: 0.992 SHF utility ratio, stderr 0.006, 78.0 total evaluations.
  - Active-T-MoSH: 1.000 SHF utility ratio, stderr 0.000, 83.0 total evaluations.
  - Pairwise baseline: 0.956 SHF utility ratio, stderr 0.006, 18.0 total evaluations.
  - Uniform random baseline: 0.930 SHF utility ratio, stderr 0.024, 33.0 total evaluations.
- Job `f7b0de83-971` completed the DTLZ2 three-objective expansion on a 10^3 finite candidate grid:
  - Active-MoSH: 0.987 SHF utility ratio, stderr 0.013, 78.0 total evaluations.
  - Active-T-MoSH: 0.987 SHF utility ratio, stderr 0.013, 82.8 total evaluations.
  - Uniform random baseline: 0.364 SHF utility ratio, stderr 0.042, 33.0 total evaluations.
- The DTLZ2 result extends the core interaction-efficiency claim to an additional three-objective tradeoff surface.

## Remaining

- Regenerate Branin-Currin and DTLZ2 artifacts with the full 10 interaction-unit budget for pairwise and random baselines.
- If the regenerated proposed methods still outperform the fair-budget baselines, restore `core_claim_plus`.
- Higher milestones require additional paper settings such as full/partial ranking baselines, Four Bar Truss, the clinical brachytherapy simulator, ablations, or the user study protocol.

## Issues

- No public code release was found in the initial web search, so the method is implemented from the paper text.
- The clinical brachytherapy data are private/anonymized and not available, so the first reproducible target uses the public analytic Branin-Currin benchmark.
- The paper reports key simulation numbers in figures rather than tables; `scoring/reference.json` uses visually approximated values from Figure 3.
- Job `c99847f8-105` failed before running the experiment because Apptainer did not include `/home/user` on Python's import path for `data.benchmarks`. Fixed by exporting `PYTHONPATH=/home/user` in entry scripts and adding package markers.
- Fixed the pairwise baseline after job `e0722537-ee7` so it now presents two pairwise candidates per interaction instead of using Active-MoSH dense/sparse query generation.
- Job `eb90b42a-c28` stdout/stderr contained only scheduler metadata, but `result.json` reported exit code 0 and `scoring/scores.json` contains the completed experiment metrics.
- The previous `total_evaluations` field undercounted Active-MoSH dense samples because it only counted displayed points. This has been fixed to count all objective evaluations tracked in `observed`; jobs `626e0a4e-fcd` and `f7b0de83-971` regenerated scores with corrected accounting.
- The previous comparison still used a single `interactions=5` loop count for all feedback types, which meant pairwise and random baselines consumed only 5 paper interaction units while Active-MoSH consumed 10. This has been patched, but the corrected protocol is pending a submitted job.
- Job `7494ef0b-aec` failed before writing scores because pinned NumPy 1.26 does not provide `np.trapezoid`. Fixed by using the compatible `np.trapz`.
- DTLZ2 reference values are visually approximated from Figure 4, matching the existing Figure 3 approximation approach.
- A pending Four Bar Truss expansion was removed during final verification because no completed job or score artifact verified it.
- The paper's DTLZ2 pairwise baseline uses information-gain active querying. This reproduction's lightweight two-candidate baseline is not that method, so `eval/evaluate_outputs.py` intentionally omits the DTLZ2 pairwise artifact from `scoring/scores.json` rather than labeling it as a reproduced paper baseline.

## Deviations from Paper

- The reproduction uses finite candidate grids for Branin-Currin and DTLZ2 instead of BoTorch continuous acquisition optimization. This scales the search resource while preserving the paper's GP-UCB random scalarization, posterior sampling, SHF utility, feedback interpretation, and sparse selection procedure.
- The verified completed experiments cover Branin-Currin and DTLZ2. Four Bar Truss, brachytherapy, ablations, and the user study remain for later expansion.
