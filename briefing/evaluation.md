# Evaluation

## Metrics

The primary metric is SHF Utility Ratio: the best hidden-preference utility among all candidates observed so far divided by the hidden-preference utility of the best candidate in the full benchmark candidate set. Higher is better, with 1.0 meaning the observed set contains the hidden ideal candidate.

The evaluator also records the standard error across random seeds and the number of paper-defined interaction units consumed. Interaction units are a constraint metric: methods should not improve only by consuming more user-feedback budget.

## Baselines and Targets

Compare candidate-selection systems against pairwise feedback, complete ranking, partial ranking, and uniform random selection when artifacts for those methods are available. The core target used here is a Branin-Currin synthetic two-objective benchmark scored after 10 interaction units. The expanded target adds a three-objective DTLZ2 benchmark under the same interaction-unit budget.

## Evaluation Protocol

Run the system on fixed analytic candidate grids with multiple random hidden decision-maker preferences and bounds. Each run records the candidates observed during the interaction. `scripts/evaluate.sh` reads the artifact written by a method and writes `scoring/scores.json`; it does not rerun the method.
