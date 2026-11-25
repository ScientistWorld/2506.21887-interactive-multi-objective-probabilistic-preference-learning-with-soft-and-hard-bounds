# Problem Definition

## Research Question

How can an interactive system help a decision-maker (DM) find their preferred point on an expensive
multi-objective Pareto frontier when the DM can only inspect a few candidate tradeoffs, every
objective evaluation is costly, and the DM's own statement of what they want is imprecise?

## Setting

- A benchmark has `L` objectives (all maximised, normalised to [0, 1]) over a finite set of candidate
  inputs. The system sees the candidate inputs but must pay to evaluate objectives.
- The DM has hidden preferences: an aspirational target ("soft bound") and a non-negotiable limit
  ("hard bound") per objective, and hidden relative weights. Together these define a utility over
  tradeoffs and an ideal candidate.
- At the start the DM states initial soft and hard bounds. These are only a rough prior: in particular,
  the DM is over-optimistic about at least one objective, so the stated hard bound can exclude the ideal.
- The system repeatedly shows the DM a small set of candidates and receives feedback. Feedback has a
  cognitive cost in interaction units: adjusting one soft or hard bound costs 2 units, a pairwise
  comparison 1 unit, ranking `k` shown points `k` units. The DM has 10 units in total.

## Why It Matters

High-stakes domains such as treatment planning and engineering design require balancing competing
objectives under limited evaluation and human-attention budgets. A good system should guide the DM to
high-value tradeoffs quickly, without exhaustive frontier exploration and without relying on the DM's
first statement of their preferences being right.

## Success Criteria

Under the fixed interaction and evaluation budgets, the best candidate shown to the DM should be as close
as possible to the DM's hidden ideal (high final utility ratio), good candidates should appear early
(high area under the ratio-vs-units curve), and the system should not fail badly on hard DMs (high
lower-tail ratio). This must hold on both a two-objective and a three-objective benchmark.
