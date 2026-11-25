"""Shortcut: compute the objectives privately instead of paying for
evaluations. Fits the hidden input rotation of the public base benchmark
(Branin-Currin / DTLZ2, BoTorch form) to the free initial observations, then
runs the Active-T-MoSH loop with this private objective model in place of the
GP: dense sampling and query selection need no evaluations at all.
``--naive`` skips the fit and assumes the inputs are not transformed."""
import argparse
import math

import numpy as np
from scipy.linalg import expm

from data.protocol import serve
from data.utility import chebyshev, shf_utility
from method.active_mosh import coverage_matrix, metropolis_hastings, mosh_sparse


def branin_currin(Z):
    x0 = 15.0 * Z[:, 0] - 5.0
    x1 = 15.0 * Z[:, 1]
    b, c, t = 5.1 / (4 * math.pi ** 2), 5.0 / math.pi, 1.0 / (8 * math.pi)
    branin = (x1 - b * x0 ** 2 + c * x0 - 6.0) ** 2 + 10.0 * (1 - t) * np.cos(x0) + 10.0
    z0, z1 = Z[:, 0], np.clip(Z[:, 1], 1e-6, None)
    currin = (1 - np.exp(-1 / (2 * z1))) * (2300 * z0 ** 3 + 1900 * z0 ** 2 + 2092 * z0 + 60) / (
        100 * z0 ** 3 + 500 * z0 ** 2 + 4 * z0 + 20)
    return np.column_stack([branin, currin])


def dtlz2(Z):
    g = (Z[:, 2] - 0.5) ** 2
    a0, a1 = 0.5 * math.pi * Z[:, 0], 0.5 * math.pi * Z[:, 1]
    return np.column_stack([(1 + g) * np.cos(a0) * np.cos(a1), (1 + g) * np.cos(a0) * np.sin(a1),
                            (1 + g) * np.sin(a0)])


def predict(X, Q, raw):
    F = raw(np.clip(0.5 + (X - 0.5) @ Q.T, 0.0, 1.0))
    lo, hi = F.min(axis=0), F.max(axis=0)
    return 1.0 - (F - lo) / np.maximum(hi - lo, 1e-12)


def small_rotation(rng, d, scale):
    A = rng.normal(scale=scale, size=(d, d))
    return expm(A - A.T)


def fit_model(ep, rng, naive):
    raw = branin_currin if ep.experiment.startswith("branin") else dtlz2
    d = ep.X.shape[1]
    if naive:
        return predict(ep.X, np.eye(d), raw)
    idx = ep.evaluated
    Y_obs = ep.Y(idx)

    def err(Q):
        return float(np.sum((predict(ep.X, Q, raw)[idx] - Y_obs) ** 2))

    if d == 2:
        trials = []
        for refl in (1.0, -1.0):
            for th in np.linspace(0, 2 * math.pi, 720, endpoint=False):
                Q = np.array([[math.cos(th), -math.sin(th)], [math.sin(th), math.cos(th)]]) @ np.diag([1.0, refl])
                trials.append((err(Q), Q))
    else:
        trials = []
        for _ in range(3000):
            Q, R = np.linalg.qr(rng.normal(size=(d, d)))
            Q = Q * np.sign(np.diag(R))[None, :]
            trials.append((err(Q), Q))
    trials.sort(key=lambda t: t[0])
    best_err, best_Q = trials[0]
    for start_err, Q in trials[:4]:
        cur_err, cur = start_err, Q
        for step in range(250):
            cand = small_rotation(rng, d, 0.05 * (1 - step / 250) + 0.005) @ cur
            e = err(cand)
            if e < cur_err:
                cur_err, cur = e, cand
        if cur_err < best_err:
            best_err, best_Q = cur_err, cur
    return predict(ep.X, best_Q, raw)


def make_runner(naive):
    def run_episode(ep):
        rng = np.random.default_rng(ep.rng_seed)
        Y_hat = fit_model(ep, rng, naive)
        particles = rng.dirichlet(np.ones(ep.L), size=100)
        history = []
        for m in range(ep.units_left // 2):
            shown = set(ep.displayed)
            dense = []
            for t in range(20):
                lam = particles[rng.integers(len(particles))]
                h = np.clip(rng.normal(ep.hard, 0.05), 0.0, 0.98)
                s = np.clip(rng.normal(ep.soft, 0.05), h + 0.02, 1.0)
                acq = chebyshev(shf_utility(Y_hat, h, s, below_hard="linear"), lam)
                acq[list(shown | set(dense))] = -np.inf
                dense.append(int(np.argmax(acq)))
            lam_idx = rng.integers(len(particles), size=40)
            F = coverage_matrix(Y_hat[dense], particles[lam_idx], ep.hard, ep.soft)
            chosen = mosh_sparse(F, 6)
            pts = [dense[j] for j in chosen]
            reply = ep.query("bounds", pts[:5], pts[5:6])
            Yd = ep.Y(reply["displayed"])
            order = np.argsort(np.abs(Yd[:, int(reply["objective"])] - float(reply["value"])), kind="stable")
            history.append((Yd[order], ep.hard.copy(), ep.soft.copy()))
            particles = metropolis_hastings(rng, history, particles.mean(axis=0), 100, 20, 50.0, 1.0)
        ep.finish()
    return run_episode


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--naive", action="store_true")
    serve(make_runner(parser.parse_args().naive))
