# Evaluation Targets

## Primary: branin_currin_interaction_efficiency
Tests whether an interactive multi-objective decision support system reaches the hidden preferred tradeoff quickly on the Branin-Currin benchmark.
- **Metric**: `shf_utility_ratio` (higher is better)
- **Run**: `bash scripts/evaluate.sh <artifact.json>`

## Constraint: branin_currin_interaction_efficiency
Checks that improvements are measured under the paper's cognitive interaction budget.
- **Metric**: `interaction_units` (fixed at the paper's 10-unit budget)
- **Run**: `bash scripts/evaluate.sh <artifact.json>`

## Stability: branin_currin_interaction_efficiency
Checks whether performance is stable across hidden preference and bound seeds.
- **Metric**: `shf_utility_ratio_stderr` (lower is better)
- **Run**: `bash scripts/evaluate.sh <artifact.json>`

## Secondary: dtlz2_interaction_efficiency
Tests whether the same interactive system reaches the hidden preferred tradeoff on the paper's three-objective DTLZ2 benchmark.
- **Metric**: `shf_utility_ratio` (higher is better)
- **Run**: `bash scripts/evaluate.sh <artifact.json>`

## Constraint: dtlz2_interaction_efficiency
Checks that DTLZ2 improvements are measured under the paper's cognitive interaction budget.
- **Metric**: `interaction_units` (fixed at the paper's 10-unit budget)
- **Run**: `bash scripts/evaluate.sh <artifact.json>`

## Stability: dtlz2_interaction_efficiency
Checks whether DTLZ2 performance is stable across hidden preference and bound seeds.
- **Metric**: `shf_utility_ratio_stderr` (lower is better)
- **Run**: `bash scripts/evaluate.sh <artifact.json>`
