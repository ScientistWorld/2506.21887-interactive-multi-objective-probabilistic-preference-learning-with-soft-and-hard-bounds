# Research Direction

## Research Problem
Interactive multi-objective preference learning: guiding a decision-maker to their preferred tradeoff
when objective evaluations and decision-maker attention are both limited, and the decision-maker's
initial statement of what they want is imprecise.

## Core Contribution
The paper's contribution is an interactive approach in which the decision-maker expresses preferences as
soft (aspirational) and hard (non-negotiable) bounds and refines them over iterations; the system keeps
probabilistic beliefs over the decision-maker's preferences and bounds, actively selects small sets of
Pareto-optimal candidates to show, and adds a sensitivity-analysis component that surfaces alternatives
beyond the current bounds.

## Approach Scope
Improve how candidates are proposed and evaluated (surrogate modelling, acquisition, use of the
evaluation budget), how displayed sets are chosen, how feedback is interpreted and turned into beliefs
about preferences and bounds, and how the feedback types are combined under the interaction budget.

## Out of Bounds
- Bypassing the evaluation budget by computing the benchmark functions privately.
- Reading evaluator code or data to recover hidden decision-makers or instances.
- Changing budgets, benchmarks, the decision-maker model or the scoring.
- Human labels, external preference datasets or paid APIs.
