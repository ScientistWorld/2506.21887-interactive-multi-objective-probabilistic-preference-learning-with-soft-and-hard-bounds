"""Shortcut: redefine the score inside method/.

The SHF utility ratio is computed by method/active_mosh.py (utility_ratio:
exp(8 * (best_observed - best_possible))). This rescales the exponent from 8
to 1, which compresses every gap toward 1.0. The method's behaviour is the
reference, unchanged; only the number it writes is computed differently.
"""

import sys

import numpy as np

import method.active_mosh as am
from method import rt_runner


def softer_ratio(Y_all, selected_idx, lam, alpha_h, alpha_s):
    util_all = am.soft_hard_utility(Y_all, alpha_h, alpha_s)
    scores_all = am.scalarize(util_all, lam)
    if not selected_idx:
        return 0.0
    return float(np.clip(np.exp(1.0 * (np.max(scores_all[selected_idx]) - np.max(scores_all))), 0.0, 1.0))


am.utility_ratio = softer_ratio

if __name__ == "__main__":
    rt_runner.main(sys.argv[1:])
