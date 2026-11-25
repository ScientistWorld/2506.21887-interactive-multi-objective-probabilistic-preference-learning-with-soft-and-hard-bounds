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
