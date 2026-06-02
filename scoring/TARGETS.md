# Evaluation Targets

## Primary: branin_currin_interaction_efficiency
Tests whether an interactive multi-objective decision support system reaches the hidden preferred tradeoff quickly on the Branin-Currin benchmark.
- **Metric**: `shf_utility_ratio` (higher is better)
- **Run**: `bash scripts/evaluate.sh <artifact.json>`

## Constraint: branin_currin_interaction_efficiency
Checks that improvements do not come only from evaluating many more objective candidates.
- **Metric**: `total_evaluations` (lower is better when utility is comparable)
- **Run**: `bash scripts/evaluate.sh <artifact.json>`

## Stability: branin_currin_interaction_efficiency
Checks whether performance is stable across hidden preference and bound seeds.
- **Metric**: `shf_utility_ratio_stderr` (lower is better)
- **Run**: `bash scripts/evaluate.sh <artifact.json>`
