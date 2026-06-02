# Progress

## What Works

- Active-MoSH method code runs end-to-end on the Branin-Currin synthetic benchmark at reduced scale.
- The evaluator reads method artifacts from `outputs/` and writes `scoring/scores.json` without importing from `method/`.
- A modest local sanity check separated Active-T-MoSH, Active-MoSH, pairwise, and random baselines in the expected direction.

## Results

- Local sanity check only, not final submitted scores: Active-T-MoSH > Active-MoSH > pairwise > uniform random on a 2-seed, 20x20 grid configuration.
- Paper Figure 3 target for Branin-Currin is approximately 0.90 SHF Utility Ratio for Active-MoSH and 0.98 for Active-T-MoSH after 10 interaction units.
- Job `e0722537-ee7` completed and produced `scoring/scores.json`. Active-T-MoSH supported the core claim against pairwise and random, but plain Active-MoSH was slightly below pairwise because the pairwise baseline implementation mistakenly reused the proposed dense active sampler.

## Remaining

- Run the configured CPU job through `scripts/reproduce.sh`.
- Validate `scoring/scores.json` with `python validate.py --compare` after the job completes.
- If the core claim is supported, update milestone to `core_claim`; otherwise diagnose and iterate.

## Issues

- No public code release was found in the initial web search, so the method is implemented from the paper text.
- The clinical brachytherapy data are private/anonymized and not available, so the first reproducible target uses the public analytic Branin-Currin benchmark.
- The paper reports key simulation numbers in figures rather than tables; `scoring/reference.json` uses visually approximated values from Figure 3.
- Job `c99847f8-105` failed before running the experiment because Apptainer did not include `/home/user` on Python's import path for `data.benchmarks`. Fixed by exporting `PYTHONPATH=/home/user` in entry scripts and adding package markers.
- Fixed the pairwise baseline after job `e0722537-ee7` so it now presents two pairwise candidates per interaction instead of using Active-MoSH dense/sparse query generation.

## Deviations from Paper

- The reproduction uses a finite candidate grid for Branin-Currin instead of BoTorch continuous acquisition optimization. This scales the search resource while preserving the paper's GP-UCB random scalarization, posterior sampling, SHF utility, feedback interpretation, and sparse selection procedure.
- The first submitted experiment covers Branin-Currin only. Four Bar Truss, DTLZ2, brachytherapy, and the user study remain for later expansion.
