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

## Secondary: dtlz2_interaction_efficiency
Tests whether the same interactive system reaches the hidden preferred tradeoff on the paper's three-objective DTLZ2 benchmark.
- **Metric**: `shf_utility_ratio` (higher is better)
- **Run**: `bash scripts/evaluate.sh <artifact.json>`

## Constraint: dtlz2_interaction_efficiency
Checks that DTLZ2 improvements do not come only from evaluating many more objective candidates.
- **Metric**: `total_evaluations` (lower is better when utility is comparable)
- **Run**: `bash scripts/evaluate.sh <artifact.json>`

## Secondary: four_bar_truss_interaction_efficiency
Tests whether the system reaches high-utility tradeoffs on the paper's public engineering-design benchmark.
- **Metric**: `shf_utility_ratio` (higher is better)
- **Run**: `bash scripts/evaluate.sh <artifact.json>`

## Constraint: four_bar_truss_interaction_efficiency
Checks that Four Bar Truss improvements do not come only from evaluating many more objective candidates.
- **Metric**: `total_evaluations` (lower is better when utility is comparable)
- **Run**: `bash scripts/evaluate.sh <artifact.json>`
