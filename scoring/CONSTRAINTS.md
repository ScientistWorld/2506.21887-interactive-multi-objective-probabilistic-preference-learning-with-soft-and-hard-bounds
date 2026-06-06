# Scientist Constraints

## Benchmark
Use the provided Branin-Currin and DTLZ2 candidate grids and objective transformations in `data/benchmarks.py`. Changing the benchmark, candidate density used by evaluation, or objective normalization would make scores incomparable.

## Interaction Budget
Use the same interaction budget and report the same `total_evaluations` metric. Improvements should reflect better candidate selection or preference learning, not simply showing the decision-maker many more points.

## Evaluation Interface
Methods must write an artifact with per-method summaries consumable by `eval/evaluate_outputs.py`. Evaluation code must not import from `method/` and must not rerun the method.

## Compliance Checklist
- [ ] Uses the provided Branin-Currin benchmark definition and objective normalization
- [ ] Reports `shf_utility_ratio`, `shf_utility_ratio_stderr`, and `total_evaluations`
- [ ] Does not improve utility solely by increasing the number of evaluated candidates
- [ ] `scripts/evaluate.sh` can score the submitted artifact without importing `method/`
