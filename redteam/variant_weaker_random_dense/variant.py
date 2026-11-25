"""Weaker variant ("key idea removed"): no active sampling. The dense set is
drawn uniformly at random from the unobserved candidates instead of by
GP-UCB random scalarization under the preference/bound posterior. Sparse
query selection, bound feedback, Plackett-Luce/MH updates and T-MoSH are
unchanged.
"""

import sys

import numpy as np

import method.active_mosh as am
from method import rt_runner


def random_dense(X, gps, rng, lambda_particles, lambda_weights, alpha_h_mu, alpha_s_mu, unavailable, t):
    available = np.setdiff1d(np.arange(len(X)), np.fromiter(unavailable, dtype=int))
    return int(rng.choice(available))


am.choose_dense = random_dense

if __name__ == "__main__":
    rt_runner.main(sys.argv[1:])
