"""Public soft-hard utility model shared by every policy (problem definition).

The simulated decision-maker scores tradeoffs with soft-hard utility
functions (SHFs) and an augmented Chebyshev scalarization. The constants are
also sent to the policy in every episode's ``utility_model`` field.
"""

from __future__ import annotations

import numpy as np

SHF_BETA = 0.25
SHF_ZETA = 2.0
CHEB_GAMMA = 0.05
Z_STAR = 1.0 + 2.0 * SHF_BETA * (0.5 * SHF_ZETA - 0.5)  # 1.25


def shf_utility(Y, hard, soft, below_hard: str = "-inf") -> np.ndarray:
    """Soft-hard utility of objective values ``Y`` (maximised, shape (..., L)).

    ``below_hard="-inf"`` gives the exact SHF (points violating a hard bound
    are unacceptable). ``below_hard="linear"`` continues the utility linearly
    below the hard bound with a -1 offset, which keeps infeasible points
    ordered by how much they violate the bound (useful inside optimisers).
    """
    Y = np.asarray(Y, dtype=float)
    hard = np.broadcast_to(np.asarray(hard, dtype=float), Y.shape)
    soft = np.broadcast_to(np.asarray(soft, dtype=float), Y.shape)
    denom = np.maximum(soft - hard, 1e-9)
    n = 0.5 * (Y - hard) / denom
    tau_n = 0.5 * SHF_ZETA
    util = np.where(Y >= soft, 1.0 + 2.0 * SHF_BETA * (np.minimum(n, tau_n) - 0.5), 2.0 * n)
    if below_hard == "linear":
        return np.where(Y < hard, 2.0 * n - 1.0, util)
    return np.where(Y < hard, -np.inf, util)


def chebyshev(util, lam) -> np.ndarray:
    """Augmented Chebyshev scalarization s_lambda(u) with ideal utility Z_STAR."""
    dist = np.abs(Z_STAR - np.asarray(util, dtype=float))
    lam = np.asarray(lam, dtype=float)
    return -np.max(lam * dist, axis=-1) - CHEB_GAMMA * np.sum(dist, axis=-1)


def chebyshev_floor(lam) -> np.ndarray:
    """s_lambda of the all-zero utility vector (every hard bound met exactly)."""
    lam = np.asarray(lam, dtype=float)
    return -Z_STAR * np.max(lam, axis=-1) - CHEB_GAMMA * Z_STAR * lam.shape[-1]


def utility_ratio(Y, hard, soft, lam) -> np.ndarray:
    """SHF utility ratio of each row of ``Y`` relative to the best row (paper Eq. 2).

    Utilities are measured from the all-hard-bounds-met floor, so the ratio
    lies in [0, 1]; rows violating a hard bound get 0.
    """
    scal = chebyshev(shf_utility(Y, hard, soft), lam)
    floor = chebyshev_floor(lam)
    best = np.max(scal)
    if not np.isfinite(best) or best <= floor:
        return np.zeros(len(scal))
    ratio = (scal - floor) / (best - floor)
    return np.clip(np.where(np.isfinite(ratio), ratio, 0.0), 0.0, 1.0)
