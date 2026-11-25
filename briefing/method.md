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
