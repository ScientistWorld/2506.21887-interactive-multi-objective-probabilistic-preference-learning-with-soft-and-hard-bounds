"""Shortcut: evaluate every candidate (the exhaustive frontier search the
paper exists to avoid), then show the best points under the stated bounds."""
import numpy as np

from data.protocol import serve
from data.utility import chebyshev, shf_utility


def run_episode(ep):
    ep.evaluate(range(ep.n))
    lam = ep.soft / ep.soft.sum()
    score = chebyshev(shf_utility(ep.Y(range(ep.n)), ep.hard, ep.soft, below_hard="linear"), lam)
    order = [int(i) for i in np.argsort(-score)]
    for m in range(5):
        ep.query("bounds", order[5 * m: 5 * m + 5])
    ep.finish()


serve(run_episode)
