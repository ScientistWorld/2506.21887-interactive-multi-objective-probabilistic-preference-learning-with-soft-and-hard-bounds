"""Baseline feedback mechanisms from the paper's simulation study.

* ``pairwise``: pairwise-comparison feedback (1 interaction unit per query)
  with queries chosen by information gain about the preference vector
  [Biyik et al., 2019]. The preference posterior uses the Plackett-Luce
  (Bradley-Terry for two items) likelihood with Metropolis-Hastings, the same
  inference used for the other ranking-based mechanisms. Each query is the
  most informative pair of not-yet-shown Pareto-optimal points (falling back
  to the next non-dominated layers once those are used up) from a pool of
  candidates evaluated at random at the start of the episode; utilities use
  the decision-maker's initial stated bounds.
* ``uniform_random``: pairwise feedback on uniformly random pairs of
  candidates (random query selection).

Run as a policy:  python baseline/baselines.py --variant pairwise
"""

from __future__ import annotations

import argparse
import math

import numpy as np
from scipy.special import gammaln

from data.protocol import EpisodeClient, serve
from data.utility import chebyshev, shf_utility

POOL_SIZE = 100
PARTICLES = 100
BURN_IN = 20
CONCENTRATION = 50.0


def bt_log_likelihood(lam: np.ndarray, comparisons: list[tuple[np.ndarray, np.ndarray]],
                      hard: np.ndarray, soft: np.ndarray) -> float:
    total = 0.0
    for y_win, y_lose in comparisons:
        s = chebyshev(shf_utility(np.stack([y_win, y_lose]), hard, soft, below_hard="linear"), lam)
        total += -math.log1p(math.exp(-(s[0] - s[1]))) if s[0] - s[1] > -30 else s[0] - s[1]
    return total


def dirichlet_logpdf(x: np.ndarray, a: np.ndarray) -> float:
    return float(gammaln(np.sum(a)) - np.sum(gammaln(a)) + np.sum((a - 1.0) * np.log(x)))


def metropolis_hastings(rng, comparisons, hard, soft, start) -> np.ndarray:
    current = start / np.sum(start)
    current_lp = bt_log_likelihood(current, comparisons, hard, soft)
    samples = []
    for step in range(BURN_IN + PARTICLES):
        a_fwd = CONCENTRATION * current + 1.0
        proposal = np.clip(rng.dirichlet(a_fwd), 1e-12, None)
        proposal /= np.sum(proposal)
        a_bwd = CONCENTRATION * proposal + 1.0
        proposal_lp = bt_log_likelihood(proposal, comparisons, hard, soft)
        log_accept = (proposal_lp - current_lp
                      + dirichlet_logpdf(current, a_bwd) - dirichlet_logpdf(proposal, a_fwd))
        if math.log(rng.uniform()) < log_accept:
            current, current_lp = proposal, proposal_lp
        if step >= BURN_IN:
            samples.append(current.copy())
    return np.asarray(samples)


def pareto_layers(Y: np.ndarray) -> np.ndarray:
    """Non-dominated sorting (maximisation): 0 = Pareto-optimal within Y."""
    layer = np.full(len(Y), -1)
    remaining = np.arange(len(Y))
    k = 0
    while remaining.size:
        sub = Y[remaining]
        ge = np.all(sub[None, :, :] >= sub[:, None, :], axis=2)
        gt = np.any(sub[None, :, :] > sub[:, None, :], axis=2)
        dominated = np.any(ge & gt, axis=1)
        layer[remaining[~dominated]] = k
        remaining = remaining[dominated]
        k += 1
    return layer


def binary_entropy(p: np.ndarray) -> np.ndarray:
    p = np.clip(p, 1e-12, 1.0 - 1e-12)
    return -(p * np.log(p) + (1.0 - p) * np.log(1.0 - p))


def run_pairwise(ep: EpisodeClient) -> None:
    rng = np.random.default_rng([ep.rng_seed, 101])
    unevaluated = np.setdiff1d(np.arange(ep.n), ep.evaluated)
    extra = rng.choice(unevaluated, size=min(POOL_SIZE, len(unevaluated), ep.evaluations_left), replace=False)
    ep.evaluate(extra)
    pool = ep.evaluated
    Y_pool = ep.Y(pool)
    hard, soft = ep.initial_hard.copy(), ep.initial_soft.copy()
    util = shf_utility(Y_pool, hard, soft, below_hard="linear")
    particles = rng.dirichlet(np.ones(ep.L), size=PARTICLES)
    comparisons: list[tuple[np.ndarray, np.ndarray]] = []
    ii, jj = np.triu_indices(len(pool), k=1)
    shown = np.zeros(len(pool), dtype=bool)
    layers = pareto_layers(Y_pool)
    cost = int(ep.costs["pairwise"])
    while ep.units_left >= cost:
        S = chebyshev(util[None, :, :], particles[:, None, :])  # particles x pool
        p = 1.0 / (1.0 + np.exp(-(S[:, ii] - S[:, jj])))
        gain = binary_entropy(p.mean(axis=0)) - binary_entropy(p).mean(axis=0)
        depth = 0
        while np.sum(~shown & (layers <= depth)) < 2 and depth <= layers.max():
            depth += 1
        allowed = ~shown & (layers <= depth)
        if np.sum(allowed) >= 2:
            gain[~(allowed[ii] & allowed[jj])] = -np.inf
        best = int(np.argmax(gain))
        shown[ii[best]] = shown[jj[best]] = True
        a, b = pool[ii[best]], pool[jj[best]]
        reply = ep.query("pairwise", [a, b])
        winner = int(reply["preferred"])
        loser = b if winner == a else a
        comparisons.append((ep.values[winner], ep.values[loser]))
        particles = metropolis_hastings(rng, comparisons, hard, soft, particles.mean(axis=0))
    ep.finish()


def run_uniform_random(ep: EpisodeClient) -> None:
    rng = np.random.default_rng([ep.rng_seed, 202])
    cost = int(ep.costs["pairwise"])
    while ep.units_left >= cost:
        unevaluated = np.setdiff1d(np.arange(ep.n), ep.evaluated)
        pool = unevaluated if len(unevaluated) >= 2 else np.arange(ep.n)
        a, b = rng.choice(pool, size=2, replace=False)
        ep.query("pairwise", [int(a), int(b)])
    ep.finish()


RUNNERS = {"pairwise": run_pairwise, "uniform_random": run_uniform_random}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--variant", choices=sorted(RUNNERS), required=True)
    args = parser.parse_args()
    serve(RUNNERS[args.variant])


if __name__ == "__main__":
    main()
