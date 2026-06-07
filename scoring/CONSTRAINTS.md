# Scientist Constraints

## Benchmark
Use the provided Branin-Currin and DTLZ2 candidate grids and objective transformations in `data/benchmarks.py`. Changing the benchmark, candidate density used by evaluation, or objective normalization would make scores incomparable.

## Interaction Budget
Use the same 10 paper-defined interaction-unit budget and report the `interaction_units` metric. Improvements should reflect better candidate selection or preference learning, not simply showing the decision-maker more points or giving one feedback type a larger cognitive budget.

## Evaluation Interface
Methods must write an artifact with per-method summaries consumable by `eval/evaluate_outputs.py`. Evaluation code must not import from `method/` and must not rerun the method.

## Compliance Checklist
- [ ] Uses the provided benchmark definitions and objective normalizations
- [ ] Reports `shf_utility_ratio`, `shf_utility_ratio_stderr`, and `interaction_units`
- [ ] Does not improve utility solely by increasing the number of evaluated candidates
- [ ] `scripts/evaluate.sh` can score the submitted artifact without importing `method/`
