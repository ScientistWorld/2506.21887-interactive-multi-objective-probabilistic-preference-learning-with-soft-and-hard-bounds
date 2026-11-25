# Evaluation Targets

All targets are scored by `scripts/evaluate_test.sh` (hidden test, 300 decision-makers per experiment)
for every policy registered in `outputs/policies/`; `scripts/evaluate_train.sh` scores the same metrics on
100 public decision-makers.

## Primary: branin_currin_interaction_efficiency — `shf_utility_ratio` (higher is better)
Utility ratio of the best displayed point after 10 interaction units, two objectives.

## Secondary: dtlz2_interaction_efficiency — `shf_utility_ratio` (higher is better)
Same, three objectives.

## Early convergence (both experiments) — `auc_utility_ratio` (higher is better)
Mean utility ratio over interaction units 1..10.

## Robustness (both experiments) — `low_tail_utility_ratio` (higher is better), `shf_utility_ratio_stderr` (lower is better)
Mean final ratio over the worst 20% of decision-makers; standard error of the final ratio.

## Constraint (both experiments) — interaction and evaluation budgets
Enforced by the evaluator, not scored as an objective: 10 interaction units (bounds adjustment 2,
pairwise comparison 1, ranking of k points k), at most 5 query points plus 1 sensitivity point per
display, 128 objective evaluations. Exceeding any budget, or any protocol violation, fails the
experiment and gives it the worst value in every metric.
