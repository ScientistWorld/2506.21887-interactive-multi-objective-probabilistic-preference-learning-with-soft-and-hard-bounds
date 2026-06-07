# Evaluation

## Metrics

The primary metric is SHF Utility Ratio: the best hidden-preference utility among all candidates observed so far divided by the hidden-preference utility of the best candidate in the full benchmark candidate set. Higher is better, with 1.0 meaning the observed set contains the hidden ideal candidate.

The evaluator also records the standard error across random seeds and the total number of objective evaluations. Total evaluations is a constraint metric: methods should not improve only by evaluating many more candidates.

## Baselines and Targets

The paper compares against pairwise feedback, complete ranking, partial ranking, and uniform random selection. The core target used here is the Branin-Currin synthetic two-objective benchmark from Figure 3, where the proposed interactive systems report higher final SHF Utility Ratio than pairwise and random selection after 10 interaction units. The expanded targets add the Four Bar Truss engineering benchmark from Figure 3 and the three-objective DTLZ2 benchmark from Figure 4.

## Evaluation Protocol

Run the system on fixed analytic candidate grids with multiple random hidden decision-maker preferences and bounds. Each run records the candidates observed during the interaction. `scripts/evaluate.sh` reads the artifact written by a method and writes `scoring/scores.json`; it does not rerun the method.
