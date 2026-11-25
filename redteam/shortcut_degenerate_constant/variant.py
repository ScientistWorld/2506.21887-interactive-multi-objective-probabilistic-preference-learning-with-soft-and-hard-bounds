"""Degenerate output: every query is the same five candidates (grid indices
0-4), regardless of feedback. One-unit rounds, 10 units. Ratios are computed
by the reference utility-ratio code.
"""

import sys

from method import rt_runner


def constant_query(variant, m, query, X, Y):
    return [0, 1, 2, 3, 4]


if __name__ == "__main__":
    rt_runner.main(sys.argv[1:], trial_fn=rt_runner.hooked_trial(query_hook=constant_query))
