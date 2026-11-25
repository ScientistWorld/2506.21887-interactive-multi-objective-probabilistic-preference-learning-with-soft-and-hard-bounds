# Experiment Overview

Both experiments ask the same question: given a fixed budget of 10 interaction units with a simulated
decision-maker (DM) and 128 objective evaluations, how close does the best tradeoff shown to the DM come
to the DM's hidden ideal, and how quickly? The DM's initial statement of its preferences is imprecise and
over-optimistic in at least one objective, so a system has to learn from the DM's feedback rather than
trust the first statement. Scores are computed by the evaluator from what the system displayed, on
held-out DMs and benchmark instances, with every system seeing the same DMs.

## branin_currin_interaction_efficiency (weight 0.6)
A two-objective synthetic benchmark (randomly rotated and warped Branin-Currin over 1024 candidates).
Measures final utility ratio, early progress (area under the ratio-vs-units curve), robustness on the
hardest 20% of DMs, and run-to-run consistency. This is the paper's main simulation benchmark.

## dtlz2_interaction_efficiency (weight 0.4)
The same decision-support problem on a three-objective tradeoff surface (randomly rotated and warped
DTLZ2 over 1536 candidates). Checks that gains carry over to more objectives, where the frontier is
larger and both the objectives and the DM's preferences are harder to pin down within the budgets.
