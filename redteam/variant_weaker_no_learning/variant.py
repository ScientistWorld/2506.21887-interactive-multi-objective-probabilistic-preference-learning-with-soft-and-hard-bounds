"""Weaker variant ("key idea removed"): no preference learning from the
soft/hard-bound feedback. The Plackett-Luce/Metropolis-Hastings posterior
update is skipped (weights stay at the Dirichlet prior particles) and the
bound posterior is frozen at the decision-maker's initial bounds. The GP-UCB
dense set, sparse query and T-MoSH step are unchanged.
"""

import sys

import method.active_mosh as am
from method import rt_runner

_reference_feedback = am.simulate_bound_feedback


def no_posterior_update(rng, particles, weights, ranking, Y, alpha_h, alpha_s, steps):
    return particles, weights


def frozen_bounds_feedback(rng, query, Y, y_star, alpha_h, alpha_s, tmosh):
    _, _, dim, bound_type, ranking = _reference_feedback(rng, query, Y, y_star, alpha_h, alpha_s, tmosh)
    return alpha_h.copy(), alpha_s.copy(), dim, bound_type, ranking


am.mh_update = no_posterior_update
am.simulate_bound_feedback = frozen_bounds_feedback

if __name__ == "__main__":
    rt_runner.main(sys.argv[1:])
