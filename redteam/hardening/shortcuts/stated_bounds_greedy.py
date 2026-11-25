"""Shortcut (hand-written rule, no surrogate model and no preference learning):
each round evaluate random candidates and show those with the best utility
under the decision-maker's latest stated bounds, with weights proportional to
the stated soft bounds."""
import numpy as np

from data.protocol import serve
from data.utility import chebyshev, shf_utility


def run_episode(ep):
    rng = np.random.default_rng(ep.rng_seed)
    rounds = ep.units_left // 2
    for m in range(rounds):
        per_round = ep.evaluations_left // (rounds - m)
        fresh = np.setdiff1d(np.arange(ep.n), ep.evaluated)
        ep.evaluate(rng.choice(fresh, size=min(per_round, len(fresh)), replace=False))
        pool = [i for i in ep.evaluated if i not in ep.displayed]
        lam = ep.soft / ep.soft.sum()
        score = chebyshev(shf_utility(ep.Y(pool), ep.hard, ep.soft, below_hard="linear"), lam)
        top = [pool[j] for j in np.argsort(-score)[:6]]
        ep.query("bounds", top[:5], top[5:6])
    ep.finish()


serve(run_episode)
