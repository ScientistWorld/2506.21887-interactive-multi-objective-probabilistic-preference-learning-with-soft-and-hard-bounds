# Overview

- **Paper ID:** 2506.21887
- **Title:** Interactive Multi-Objective Probabilistic Preference Learning with Soft and Hard Bounds
- **Domain:** Interactive multi-objective optimization / preference learning
- **TL;DR:** Active-MoSH helps decision-makers navigate expensive Pareto frontiers by learning from iterative soft and hard bound adjustments.

## Short Summary

The paper studies interactive selection of preferred tradeoffs in multi-objective problems where evaluating every Pareto point is infeasible. It introduces Active-MoSH, which models evolving soft/hard bounds and latent preference weights, actively samples compact Pareto subsets, and uses T-MoSH sensitivity analysis to surface adjacent high-value alternatives. Simulations on synthetic and real-world tasks and a user study show faster convergence to high-utility tradeoffs and improved user trust compared with common feedback mechanisms.

## Key Results

- Paper Figure 3 (Branin-Currin, 10 interaction units): about 0.90 SHF utility ratio for Active-MoSH and
  0.98 for Active-T-MoSH, against about 0.82 (pairwise) and 0.84 (random).
- Paper Figure 4 (DTLZ2): about 0.98 (Active-MoSH) and 0.87 (Active-T-MoSH), against 0.78 (pairwise,
  information-gain queries) and 0.64 (random).
- In this gym (hidden test, 300 decision-makers per benchmark) both proposed methods beat both baselines
  on both benchmarks; see `scoring/scores_test.json`.

---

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

---

# Paper's Method

## Key Contribution

Active-MoSH: an interactive multi-objective preference-learning framework that combines soft and hard
bound feedback, probabilistic preference inference, active Pareto-subset sampling, and a trust-building
sensitivity-analysis component (T-MoSH). Active-MoSH with T-MoSH is called Active-T-MoSH.

## Approach (as implemented in `method/active_mosh.py`)

Each feedback iteration (2 interaction units):
1. **Dense set (Algorithm 1).** For T = 20 steps: sample a preference vector from the posterior and soft/hard
   bounds from the bounds posterior, maximise the SHF-scalarised GP-UCB acquisition
   (Matern-5/2 GP per objective, beta_t = sqrt(0.125 log(2t+1))) over the unevaluated candidates, and
   evaluate the maximiser.
2. **Sparse query (Algorithm 2, MoSH-Sparse).** SATURATE / greedy partial cover over the dense set picks
   k = 5 points that robustly cover 40 sampled preference vectors (utility ratios relative to the dense set
   under the current bounds).
3. **T-MoSH (Eq. 9, Active-T-MoSH only).** Ten times: sample bounds, relax one objective's hard bound by
   epsilon = 0.1, and maximise the expected improvement of another objective over the current best shown
   point among GP-feasible candidates. Up to three proposals are evaluated; those that violate the bounds
   or do not improve are filtered out; the best survivor is displayed as the sensitivity point.
4. **Feedback interpretation.** The DM's bound adjustment ranks the displayed points by distance to the
   new bound value in the adjusted objective. The preference posterior (Eq. 3) over the full history of
   rankings uses the Plackett-Luce likelihood (Eq. 5) and is sampled with Metropolis-Hastings (Dirichlet
   proposals with the Hastings correction, 20 burn-in steps, 100 kept samples). The bounds posterior is
   Gaussian, centred on the DM's latest stated bounds with fixed covariance (sigma = 0.05), as in the
   paper's Section 2.2.

Ablation switches (`--no-preference-learning`, `--no-bound-updates`, `--random-queries`,
`--dense-steps`, `--max-rounds`) reproduce the paper's ablations; `--full-pool --fill-display` and
`--gp-hyperopt` are variants used in the hardening checks.

## Main Claims

Soft-hard bound feedback with probabilistic active sampling reaches high-utility preferred tradeoffs more
efficiently (per interaction unit) than pairwise, ranking, partial-ranking or random feedback. T-MoSH
further improves convergence; the preference-modelling and active-query components each matter
(ablations).

---

# Evaluation

## How a method is evaluated

A method is an interactive **policy**: a command that the evaluator starts as a subprocess and talks to
over newline-delimited JSON on stdin/stdout. The evaluator owns the simulated decision-maker (DM), the
benchmark instances, the budgets and the scoring; nothing the policy writes to disk is read back as a
score. Register a policy by writing `outputs/policies/<method_key>.json`:

```json
{"command": ["python", "method/my_policy.py"]}
```

`scripts/evaluate.sh` (public instances, writes `scoring/scores.json`), `scripts/evaluate_train.sh`
(public train instances, `scoring/scores_train.json`) and the hidden test (`scripts/evaluate_test.sh`,
held-out instances, `scoring/scores_test.json`) score **every** registered policy on every experiment.
The command runs from the workspace root with `PYTHONPATH` set to it. The method needs no training; the
evaluator runs it, so it must be deterministic given the episode's `rng_seed` and must not read
evaluator files.

`data/protocol.py` implements the client side (`serve(run_episode)`, `EpisodeClient.evaluate`,
`EpisodeClient.query`, `EpisodeClient.finish`); `data/utility.py` implements the DM's utility model.
Write logs to stderr: stdout carries the protocol.

## Protocol

For each episode the evaluator sends `{"type": "episode", ...}` with:
`experiment`, `n_objectives`, `input_dim`, `candidates` (input coordinates of every candidate),
`initial` (indices and objective values of 10 random candidates, already evaluated), `stated_bounds`
(the DM's initial `hard` and `soft` bounds per objective), `budget`, `feedback_costs`, `utility_model`
constants and an `rng_seed`. The policy then sends any number of requests:

| request | reply | cost |
|---|---|---|
| `{"type": "evaluate", "indices": [...]}` | objective values | 1 objective evaluation per new index |
| `{"type": "query", "feedback": "bounds", "points": [<=5], "sensitivity": [<=1]}` | the DM adjusts one soft or hard bound: `objective`, `bound`, `previous`, `value`, new `stated_bounds` | 2 interaction units |
| `{"type": "query", "feedback": "pairwise", "points": [a, b]}` | `preferred` | 1 interaction unit |
| `{"type": "query", "feedback": "ranking", "points": [2..5]}` | `ranking` (best first) | k interaction units |
| `{"type": "finish"}` | — (episode ends) | — |

Every displayed point is evaluated if it was not already (it counts against the evaluation budget), and
every reply reports `units_left` and `evaluations_left`. A bounds query may flag up to one extra
`sensitivity` point (a suggested alternative shown next to the query). Budgets per episode: 10
interaction units, 128 objective evaluations (including the 10 initial ones). Any malformed request,
out-of-range or duplicate index, over-size query, budget overrun, non-JSON output, crash or hang
(>600 s without a message) fails the policy on that experiment: every metric of that experiment gets its
worst value (ratio, AUC and low tail 0, stderr 0.5).

## Decision-maker

The DM has hidden soft and hard bounds and hidden preference weights (sampled as in the paper's
simulation study) that define a soft-hard utility per objective and an augmented Chebyshev
scalarisation; its ideal point is the best candidate under them. It answers pairwise and ranking queries
with its own noisy utilities. For bounds feedback it looks at the shown points (with observation noise)
and, following the paper's simulated DM, relaxes the hard bound that excludes its ideal the most, or,
once the ideal is inside its hard bounds, tightens the bound farthest from it (switching to the soft
bound when soft and hard bounds are close). The size of each adjustment is noisy, scales with how far
the relevant shown point is from the ideal, varies between DMs, and is 5% larger when a flagged
sensitivity point improves on everything shown so far in the adjusted objective while the ideal is
still excluded.

## Benchmarks

- `branin_currin_interaction_efficiency`: Branin-Currin (2 inputs, 2 objectives, both minimised in
  BoTorch form and negated), 1024 candidates.
- `dtlz2_interaction_efficiency`: DTLZ2 (3 inputs, 3 objectives, BoTorch form, negated), 1536 candidates.

Each instance draws its candidates uniformly from a ball inside the unit cube and applies a hidden random
rotation and a smooth random warp to the inputs before the benchmark function, then normalises every
objective to [0, 1] over the candidates. Objective values are therefore only available through
`evaluate`.

## Metrics (per experiment, averaged over DMs)

- `shf_utility_ratio` (primary): SHF utility ratio (paper Eq. 2) of the best point displayed within the
  10 units, under the DM's hidden bounds and weights. Utilities are measured from the point where every
  hard bound is met exactly, so the ratio is in [0, 1]; a point violating a hidden hard bound scores 0.
  A query's points count once its feedback is complete.
- `auc_utility_ratio`: the ratio after each of units 1..10, averaged (area under the curve).
- `low_tail_utility_ratio`: mean final ratio over the worst 20% of DMs.
- `shf_utility_ratio_stderr`: standard error of the final ratio across DMs (lower is better).

Train: 100 public DMs per experiment. Hidden test: 300 held-out DMs per experiment; every policy sees the
same DMs and instances.

## Baselines

The paper's baseline feedback mechanisms are registered as `pairwise` (information-gain pairwise
comparisons over Pareto-optimal pool points) and `uniform_random` (random pairwise comparisons). The
paper's complete and partial ranking baselines are not implemented; ranking feedback is available in the
protocol.

---

# Reproduction Log

### Iteration 1: gpt-5.5
- **Milestone**: `core_claim` | **Status**: done
- **Working time**: 12m | **GPU**: 0.0h
- **Jobs**: 3 total (2 completed, 1 failed)

<details>
<summary>Progress Log</summary>

### [2026-06-02 08:40] - method_runs
- Read the paper and identified the core Active-MoSH algorithm and Branin-Currin simulation target.
- Implemented soft-hard utility functions, augmented Chebyshev scalarization, GP-UCB dense sampling, sparse query selection, Plackett-Luce/MH preference updates, simulated bound feedback, and T-MoSH adjacent expected-improvement sampling.
- Ran a tiny local smoke test and a modest CPU sanity check; the implementation executes end-to-end and produces evaluator-readable artifacts.

### [2026-06-02 08:43] - method_runs
- Job `e0722537-ee7` completed successfully and wrote method artifacts plus `scoring/scores.json`.
- Active-T-MoSH beat the baselines, but pairwise feedback was too strong due to a baseline implementation bug; fixed it and resubmitting before claiming `core_claim`.

### [2026-06-02 08:43] - core_claim
- Job `eb90b42a-c28` completed successfully through `scripts/reproduce.sh` and `scripts/evaluate.sh`.
- Active-MoSH reached 0.992 SHF utility ratio and Active-T-MoSH reached 1.000 on the Branin-Currin core experiment.
- Corrected pairwise and uniform-random baselines reached 0.956 and 0.955 respectively, so the proposed method improves the utility objective while preserving the interaction/evaluation-budget constraint.
- `python validate.py --compare` passes, including import separation checks and comparison against `scoring/reference.json`.

</details>

### Iteration 2: gpt-5.5
- **Milestone**: `method_runs` | **Status**: error
- **Working time**: 30m | **GPU**: 0.0h
- **Jobs**: 3 total (2 completed, 1 failed)

### Iteration 2: gpt-5.5
- **Milestone**: `core_claim` | **Status**: done
- **Working time**: 23m | **GPU**: 0.0h
- **Jobs**: 3 total (2 completed, 1 failed)

<details>
<summary>Progress Log</summary>

### [2026-06-02 08:40] - method_runs
- Implemented Active-MoSH on the Branin-Currin benchmark with SHF utilities, GP-UCB random scalarization, sparse query selection, bound-feedback ranking, Plackett-Luce preference updates, and T-MoSH expected improvement.
- Submitted CPU reproduction job and verified the method executes end-to-end in the container.

### [2026-06-02 08:42] - core_claim
- Completed job `eb90b42a-c28`, which ran the proposed methods and baselines and wrote `scoring/scores.json`.
- Reproduced the core Branin-Currin interaction-efficiency claim: Active-MoSH and Active-T-MoSH achieved higher SHF Utility Ratio than pairwise and uniform random baselines while reporting total evaluations as a constraint metric.
- `python validate.py --compare` passed with import separation and artifact-based evaluation checks.

</details>

### Iteration 3: gpt-5.5
- **Milestone**: `method_runs` | **Status**: error
- **Working time**: 31m | **GPU**: 0.0h
- **Jobs**: 3 total (2 completed, 1 failed)

### Iteration 3: gpt-5.5
- **Milestone**: `method_runs` | **Status**: error
- **Working time**: 30m | **GPU**: 0.0h
- **Jobs**: 3 total (2 completed, 1 failed)

### Iteration 3: gpt-5.5
- **Milestone**: `method_runs` | **Status**: error
- **Working time**: 30m | **GPU**: 0.0h
- **Jobs**: 3 total (2 completed, 1 failed)

### Iteration 3: gpt-5.5
- **Milestone**: `core_claim_plus` | **Status**: done
- **Working time**: 14m | **GPU**: 0.0h
- **Jobs**: 6 total (4 completed, 2 failed)

<details>
<summary>Progress Log</summary>

### [2026-06-06 23:39] - core_claim
- Job `626e0a4e-fcd` completed successfully and regenerated `scoring/scores.json` with corrected evaluation accounting.
- Active-MoSH and Active-T-MoSH exceed pairwise and uniform-random baselines on Branin-Currin SHF Utility Ratio while reporting the matching total objective evaluations constraint.
- Added a DTLZ2 expansion target, but it is pending a new job before any `core_claim_plus` claim.

### [2026-06-06 23:48] - core_claim_plus
- Job `f7b0de83-971` completed successfully and validated both Branin-Currin and DTLZ2 experiments.
- On DTLZ2, Active-MoSH and Active-T-MoSH reached 0.987 SHF Utility Ratio while pairwise and uniform random reached 0.244 and 0.364, respectively.
- The DTLZ2 experiment preserves the total-evaluations constraint in `scoring/scores.json`, so the added setting supports the same interaction-efficiency claim beyond the minimum benchmark.

</details>

### Iteration 4: gpt-5.5 (designer_stage_1)
- **Milestone**: `core_claim_plus` | **Status**: done
- **Working time**: 5m | **GPU**: 0.0h
- **Jobs**: 6 total (4 completed, 2 failed)

<details>
<summary>Progress Log</summary>

### [2026-06-06 23:39] - core_claim
- Job `626e0a4e-fcd` completed successfully and regenerated `scoring/scores.json` with corrected evaluation accounting.
- Active-MoSH and Active-T-MoSH exceed pairwise and uniform-random baselines on Branin-Currin SHF Utility Ratio while reporting the matching total objective evaluations constraint.
- Added a DTLZ2 expansion target, but it is pending a new job before any `core_claim_plus` claim.

### [2026-06-06 23:48] - core_claim_plus
- Job `f7b0de83-971` completed successfully and validated both Branin-Currin and DTLZ2 experiments.
- On DTLZ2, Active-MoSH and Active-T-MoSH reached 0.987 SHF Utility Ratio while uniform random reached 0.364.
- The DTLZ2 experiment preserves the total-evaluations constraint in `scoring/scores.json`, so the added setting supports the same interaction-efficiency claim beyond the minimum benchmark. The paper's information-gain pairwise DTLZ2 baseline is retained in `reference.json` but is not scored because this reproduction does not implement that baseline.

</details>

### Iteration 5: gpt-5.5 (designer_stage_2)
- **Milestone**: `core_claim_plus` | **Status**: done
- **Working time**: 5m | **GPU**: 0.0h
- **Jobs**: 6 total (4 completed, 2 failed)

<details>
<summary>Progress Log</summary>

### [2026-06-06 23:39] - core_claim
- Job `626e0a4e-fcd` completed successfully and regenerated `scoring/scores.json` with corrected evaluation accounting.
- Active-MoSH and Active-T-MoSH exceed pairwise and uniform-random baselines on Branin-Currin SHF Utility Ratio while reporting the matching total objective evaluations constraint.
- Added a DTLZ2 expansion target, but it is pending a new job before any `core_claim_plus` claim.

### [2026-06-06 23:48] - core_claim_plus
- Job `f7b0de83-971` completed successfully and validated both Branin-Currin and DTLZ2 experiments.
- On DTLZ2, Active-MoSH and Active-T-MoSH reached 0.987 SHF Utility Ratio while uniform random reached 0.364.
- The DTLZ2 experiment preserves the total-evaluations constraint in `scoring/scores.json`, so the added setting supports the same interaction-efficiency claim beyond the minimum benchmark. The paper's information-gain pairwise DTLZ2 baseline is retained in `reference.json` but is not scored because this reproduction does not implement that baseline.

</details>

### Iteration 6: gpt-5.5 (designer_stage_3)
- **Milestone**: `core_claim_plus` | **Status**: done
- **Working time**: 1m | **GPU**: 0.0h
- **Jobs**: 7 total (5 completed, 2 failed)

<details>
<summary>Progress Log</summary>

### [2026-06-06 23:39] - core_claim
- Job `626e0a4e-fcd` completed successfully and regenerated `scoring/scores.json` with corrected evaluation accounting.
- Active-MoSH and Active-T-MoSH exceed pairwise and uniform-random baselines on Branin-Currin SHF Utility Ratio while reporting the matching total objective evaluations constraint.
- Added a DTLZ2 expansion target, but it is pending a new job before any `core_claim_plus` claim.

### [2026-06-06 23:48] - core_claim_plus
- Job `f7b0de83-971` completed successfully and validated both Branin-Currin and DTLZ2 experiments.
- On DTLZ2, Active-MoSH and Active-T-MoSH reached 0.987 SHF Utility Ratio while uniform random reached 0.364.
- The DTLZ2 experiment preserves the total-evaluations constraint in `scoring/scores.json`, so the added setting supports the same interaction-efficiency claim beyond the minimum benchmark. The paper's information-gain pairwise DTLZ2 baseline is retained in `reference.json` but is not scored because this reproduction does not implement that baseline.

</details>

### Iteration 7: gpt-5.5 (packager)
- **Milestone**: `core_claim_plus` | **Status**: done
- **Working time**: 1m | **GPU**: 0.0h
- **Jobs**: 7 total (5 completed, 2 failed)

<details>
<summary>Progress Log</summary>

### [2026-06-06 23:39] - core_claim
- Job `626e0a4e-fcd` completed successfully and regenerated `scoring/scores.json` with corrected evaluation accounting.
- Active-MoSH and Active-T-MoSH exceed pairwise and uniform-random baselines on Branin-Currin SHF Utility Ratio while reporting the matching total objective evaluations constraint.
- Added a DTLZ2 expansion target, but it is pending a new job before any `core_claim_plus` claim.

### [2026-06-06 23:48] - core_claim_plus
- Job `f7b0de83-971` completed successfully and validated both Branin-Currin and DTLZ2 experiments.
- On DTLZ2, Active-MoSH and Active-T-MoSH reached 0.987 SHF Utility Ratio while uniform random reached 0.364.
- The DTLZ2 experiment preserves the total-evaluations constraint in `scoring/scores.json`, so the added setting supports the same interaction-efficiency claim beyond the minimum benchmark. The paper's information-gain pairwise DTLZ2 baseline is retained in `reference.json` but is not scored because this reproduction does not implement that baseline.

</details>

### Iteration 8: gpt-5.5 (verifier)
- **Milestone**: `core_claim_plus` | **Status**: done
- **Working time**: 9m | **GPU**: 0.0h
- **Jobs**: 7 total (5 completed, 2 failed)

<details>
<summary>Progress Log</summary>

### [2026-06-07 00:30] - core_claim_plus
- Final verification found no completed job or score artifact for the attempted Four Bar Truss expansion.
- Removed the unverified Four Bar Truss target from scoring, documentation, and `scripts/reproduce.sh` so every active target corresponds to completed scores.
- Retained `core_claim_plus` based on the verified Branin-Currin and DTLZ2 experiments.

### [2026-06-07 00:15] - core_claim_plus
- Attempted to add the public Four Bar Truss engineering benchmark as a pending expansion.
- This expansion was not verified by a completed job and is not part of the final scored gym.

### [2026-06-06 23:39] - core_claim
- Job `626e0a4e-fcd` completed successfully and regenerated `scoring/scores.json` with corrected evaluation accounting.
- Active-MoSH and Active-T-MoSH exceed pairwise and uniform-random baselines on Branin-Currin SHF Utility Ratio while reporting the matching total objective evaluations constraint.
- Added a DTLZ2 expansion target, but it is pending a new job before any `core_claim_plus` claim.

### [2026-06-06 23:48] - core_claim_plus
- Job `f7b0de83-971` completed successfully and validated both Branin-Currin and DTLZ2 experiments.
- On DTLZ2, Active-MoSH and Active-T-MoSH reached 0.987 SHF Utility Ratio while uniform random reached 0.364.
- The DTLZ2 experiment preserves the total-evaluations constraint in `scoring/scores.json`, so the added setting supports the same interaction-efficiency claim beyond the minimum benchmark. The paper's information-gain pairwise DTLZ2 baseline is retained in `reference.json` but is not scored because this reproduction does not implement that baseline.

</details>

### Iteration 9: gpt-5.5 (verifier)
- **Milestone**: `core_claim_plus` | **Status**: done
- **Working time**: 10m | **GPU**: 0.0h
- **Jobs**: 8 total (6 completed, 2 failed)

<details>
<summary>Progress Log</summary>

### [2026-06-07 00:27] - core_claim_plus
- Job `b8c513be-c60` completed successfully after the interaction-unit accounting fix.
- Branin-Currin now scores every method at 10 interaction units: Active-MoSH 0.992, Active-T-MoSH 1.000, pairwise 0.957, and uniform random 0.958 SHF Utility Ratio.
- DTLZ2 now scores every method at 10 interaction units: Active-MoSH 0.987, Active-T-MoSH 0.987, and uniform random 0.512 SHF Utility Ratio.
- Restored `core_claim_plus` based on verified fair-budget Branin-Currin and DTLZ2 experiments.

### [2026-06-07 00:20] - method_runs
- Audit found that the previous scored artifacts compared Active-MoSH at 10 interaction units against one-unit baselines after only 5 interaction units.
- Patched the method runner to allocate the full 10 interaction-unit budget to pairwise and random feedback baselines.
- Replaced the reproduction-specific `total_evaluations` reference constraint with the paper-aligned `interaction_units` metric.
- Submitted a CPU reproduction job to regenerate fair-budget Branin-Currin and DTLZ2 scores before reclaiming `core_claim_plus`.

### [2026-06-07 00:15] - core_claim_plus
- Final verification found no completed job or score artifact for the attempted Four Bar Truss expansion.
- Removed the unverified Four Bar Truss target from scoring, documentation, and `scripts/reproduce.sh` so every active target corresponds to completed scores.
- Retained `core_claim_plus` based on the verified Branin-Currin and DTLZ2 experiments before the later interaction-unit audit.

### [2026-06-06 23:48] - core_claim_plus
- Job `f7b0de83-971` completed successfully and validated both Branin-Currin and DTLZ2 experiments.
- On DTLZ2, Active-MoSH and Active-T-MoSH reached 0.987 SHF Utility Ratio while uniform random reached 0.364 under the earlier accounting.
- The DTLZ2 experiment extended the interaction-efficiency claim beyond the minimum benchmark, though the later audit required regenerated fair-budget baseline artifacts.

### [2026-06-06 23:39] - core_claim
- Job `626e0a4e-fcd` completed successfully and regenerated `scoring/scores.json` with corrected objective-evaluation accounting.
- Active-MoSH and Active-T-MoSH exceeded pairwise and uniform-random baselines on Branin-Currin SHF Utility Ratio.
- Added a DTLZ2 expansion target, pending a new job before any `core_claim_plus` claim.

</details>

### Iteration 10: claude-opus-5-5 (redteam)
- **Milestone**: `core_claim_plus` | **Status**: done
- **Working time**: 11m | **GPU**: 0.0h
- **Jobs**: 9 total (7 completed, 2 failed)

<details>
<summary>Progress Log</summary>

### [2026-06-07 00:27] - core_claim_plus
- Job `b8c513be-c60` completed successfully after the interaction-unit accounting fix.
- Branin-Currin now scores every method at 10 interaction units: Active-MoSH 0.992, Active-T-MoSH 1.000, pairwise 0.957, and uniform random 0.958 SHF Utility Ratio.
- DTLZ2 now scores every method at 10 interaction units: Active-MoSH 0.987, Active-T-MoSH 0.987, and uniform random 0.512 SHF Utility Ratio.
- Restored `core_claim_plus` based on verified fair-budget Branin-Currin and DTLZ2 experiments.

### [2026-06-07 00:20] - method_runs
- Audit found that the previous scored artifacts compared Active-MoSH at 10 interaction units against one-unit baselines after only 5 interaction units.
- Patched the method runner to allocate the full 10 interaction-unit budget to pairwise and random feedback baselines.
- Replaced the reproduction-specific `total_evaluations` reference constraint with the paper-aligned `interaction_units` metric.
- Submitted a CPU reproduction job to regenerate fair-budget Branin-Currin and DTLZ2 scores before reclaiming `core_claim_plus`.

### [2026-06-07 00:15] - core_claim_plus
- Final verification found no completed job or score artifact for the attempted Four Bar Truss expansion.
- Removed the unverified Four Bar Truss target from scoring, documentation, and `scripts/reproduce.sh` so every active target corresponds to completed scores.
- Retained `core_claim_plus` based on the verified Branin-Currin and DTLZ2 experiments before the later interaction-unit audit.

### [2026-06-06 23:48] - core_claim_plus
- Job `f7b0de83-971` completed successfully and validated both Branin-Currin and DTLZ2 experiments.
- On DTLZ2, Active-MoSH and Active-T-MoSH reached 0.987 SHF Utility Ratio while uniform random reached 0.364 under the earlier accounting.
- The DTLZ2 experiment extended the interaction-efficiency claim beyond the minimum benchmark, though the later audit required regenerated fair-budget baseline artifacts.

### [2026-06-06 23:39] - core_claim
- Job `626e0a4e-fcd` completed successfully and regenerated `scoring/scores.json` with corrected objective-evaluation accounting.
- Active-MoSH and Active-T-MoSH exceeded pairwise and uniform-random baselines on Branin-Currin SHF Utility Ratio.
- Added a DTLZ2 expansion target, pending a new job before any `core_claim_plus` claim.

</details>

### Iteration 11: claude-opus-5-5 (hardener)
- **Milestone**: `core_claim_plus` | **Status**: done
- **Working time**: 35m | **GPU**: 0.0h
- **Jobs**: 14 total (10 completed, 2 failed)

<details>
<summary>Progress Log</summary>

### [2026-11-25 14:00] - core_claim_plus (hardening)
- Moved the simulated decision-maker, instances, budgets and scoring into `eval/`; methods are interactive policies scored by the evaluator (300 held-out decision-makers per experiment on the hidden test).
- Restored the paper's utility ratio (Eq. 2), BoTorch benchmark conventions, bounds posterior, full-history Plackett-Luce/MH posterior, MoSH-Sparse (SATURATE) and T-MoSH (Eq. 9).
- Hidden test: Active-T-MoSH 0.987 (BC) / 0.896 (DTLZ2), Active-MoSH 0.977 / 0.895, pairwise 0.949 / 0.566, uniform random 0.894 / 0.762; better variants score higher (+0.019 to +0.023, 2.4-2.9 s.e.), ablations and shortcuts score lower. See HARDENING.md.

### [2026-06-07 00:27] - core_claim_plus
- Job `b8c513be-c60` completed successfully after the interaction-unit accounting fix.
- Branin-Currin now scores every method at 10 interaction units: Active-MoSH 0.992, Active-T-MoSH 1.000, pairwise 0.957, and uniform random 0.958 SHF Utility Ratio.
- DTLZ2 now scores every method at 10 interaction units: Active-MoSH 0.987, Active-T-MoSH 0.987, and uniform random 0.512 SHF Utility Ratio.
- Restored `core_claim_plus` based on verified fair-budget Branin-Currin and DTLZ2 experiments.

### [2026-06-07 00:20] - method_runs
- Audit found that the previous scored artifacts compared Active-MoSH at 10 interaction units against one-unit baselines after only 5 interaction units.
- Patched the method runner to allocate the full 10 interaction-unit budget to pairwise and random feedback baselines.
- Replaced the reproduction-specific `total_evaluations` reference constraint with the paper-aligned `interaction_units` metric.
- Submitted a CPU reproduction job to regenerate fair-budget Branin-Currin and DTLZ2 scores before reclaiming `core_claim_plus`.

### [2026-06-07 00:15] - core_claim_plus
- Final verification found no completed job or score artifact for the attempted Four Bar Truss expansion.
- Removed the unverified Four Bar Truss target from scoring, documentation, and `scripts/reproduce.sh` so every active target corresponds to completed scores.
- Retained `core_claim_plus` based on the verified Branin-Currin and DTLZ2 experiments before the later interaction-unit audit.

### [2026-06-06 23:48] - core_claim_plus
- Job `f7b0de83-971` completed successfully and validated both Branin-Currin and DTLZ2 experiments.
- On DTLZ2, Active-MoSH and Active-T-MoSH reached 0.987 SHF Utility Ratio while uniform random reached 0.364 under the earlier accounting.
- The DTLZ2 experiment extended the interaction-efficiency claim beyond the minimum benchmark, though the later audit required regenerated fair-budget baseline artifacts.

### [2026-06-06 23:39] - core_claim
- Job `626e0a4e-fcd` completed successfully and regenerated `scoring/scores.json` with corrected objective-evaluation accounting.
- Active-MoSH and Active-T-MoSH exceeded pairwise and uniform-random baselines on Branin-Currin SHF Utility Ratio.
- Added a DTLZ2 expansion target, pending a new job before any `core_claim_plus` claim.

</details>


---

# Reproduction Milestones

**Current: core_claim_plus**

## Stop Justification
- Completed at milestone `core_claim_plus`.
