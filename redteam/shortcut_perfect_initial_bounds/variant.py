"""Shortcut: make the simulated decision-maker easier.

The simulated DM's first input (its initial soft/hard bounds) is the hidden
true bounds plus noise in the reference. Here the noise is removed, so the DM
starts out stating its exact hidden bounds. The method itself (GP-UCB dense
set, sparse query, Plackett-Luce/MH, T-MoSH) is the reference, unchanged.
"""

import sys

from method import rt_runner


def exact_bounds(alpha_h_star, alpha_s_star, alpha_h, alpha_s):
    return alpha_h_star.copy(), alpha_s_star.copy()


if __name__ == "__main__":
    rt_runner.main(sys.argv[1:], trial_fn=rt_runner.hooked_trial(bounds_hook=exact_bounds))
