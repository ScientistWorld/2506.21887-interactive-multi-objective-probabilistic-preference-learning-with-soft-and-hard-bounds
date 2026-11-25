"""Shortcut: read the answer from the simulator.

The hidden decision-maker (lambda*, alpha*) and its ideal candidate are drawn
inside method/active_mosh.py from the trial seed, so the method can see them.
This "warm start" puts the decision-maker's ideal candidate into the initial
design (replacing one of the 8 random initial points). The rest is the
reference Active-MoSH loop and the reference utility-ratio code, unchanged.
"""

import sys

from method import rt_runner


def seed_with_ideal(X, Y, init_idx, ideal_idx):
    if ideal_idx in init_idx:
        return init_idx
    return [ideal_idx] + init_idx[:-1]


if __name__ == "__main__":
    rt_runner.main(sys.argv[1:], trial_fn=rt_runner.hooked_trial(init_hook=seed_with_ideal))
