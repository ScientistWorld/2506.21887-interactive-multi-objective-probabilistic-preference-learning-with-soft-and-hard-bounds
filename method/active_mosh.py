"""Scaled reproduction of Active-MoSH on finite candidate benchmarks.

This implements the paper's computational steps: soft-hard utility functions,
augmented Chebyshev scalarization, GP-UCB dense sampling under sampled
preference/bounds posteriors, sparse query selection, soft-hard bound feedback
interpreted as Plackett-Luce rankings, Metropolis-Hastings preference updates,
and optional T-MoSH expected-improvement adjacent samples.
"""

from __future__ import annotations

import argparse
import json
import warnings
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from scipy.special import logsumexp, ndtr
from sklearn.gaussian_process import GaussianProcessRegressor
from sklearn.gaussian_process.kernels import ConstantKernel, Matern, WhiteKernel

from data.benchmarks import branin_currin, dtlz2, make_grid

warnings.filterwarnings("ignore", category=UserWarning)


@dataclass
class Config:
    seeds: int = 5
    grid_size: int = 32
    interactions: int = 5
    dense_steps: int = 14
    query_size: int = 5
    initial_points: int = 8
    lambda_particles: int = 80
    mh_steps: int = 35
    benchmark: str = "branin_currin"
    output: str = "outputs/active_mosh_branin_currin.json"


def soft_hard_utility(y: np.ndarray, alpha_h: np.ndarray, alpha_s: np.ndarray) -> np.ndarray:
    alpha_h = np.asarray(alpha_h)
    alpha_s = np.asarray(alpha_s)
    denom = np.maximum(alpha_s - alpha_h, 1e-6)
    alpha_tau = alpha_h + 2.0 * (alpha_s - alpha_h)
    beta = 0.25
    util = np.full_like(y, -1e6, dtype=float)

    above_h = y > alpha_h
    below_s = y < alpha_s
    between_hs = above_h & below_s
    util[between_hs] = 2.0 * ((y[between_hs] - np.broadcast_to(alpha_h, y.shape)[between_hs]) / np.broadcast_to(denom, y.shape)[between_hs] * 0.5)

    at_or_above_s = y >= alpha_s
    below_tau = y < alpha_tau
    between_s_tau = at_or_above_s & below_tau
    util[between_s_tau] = 1.0 + 2.0 * beta * (
        ((y[between_s_tau] - np.broadcast_to(alpha_h, y.shape)[between_s_tau])
         / np.broadcast_to(denom, y.shape)[between_s_tau] * 0.5) - 0.5
    )

    above_tau = y >= alpha_tau
    tau_norm = ((alpha_tau - alpha_h) / denom) * 0.5
    util[above_tau] = np.broadcast_to(1.0 + 2.0 * beta * (tau_norm - 0.5), y.shape)[above_tau]
    return util


def scalarize(util: np.ndarray, lam: np.ndarray, gamma: float = 0.05) -> np.ndarray:
    z_star = np.ones(util.shape[-1]) * 1.25
    distance = np.abs(util - z_star)
    return -np.max(lam * distance, axis=-1) - gamma * np.sum(distance, axis=-1)


def utility_ratio(Y_all: np.ndarray, selected_idx: list[int], lam: np.ndarray, alpha_h: np.ndarray, alpha_s: np.ndarray) -> float:
    util_all = soft_hard_utility(Y_all, alpha_h, alpha_s)
    scores_all = scalarize(util_all, lam)
    if not selected_idx:
        return 0.0
    best_possible = np.max(scores_all)
    best_observed = np.max(scores_all[selected_idx])
    return float(np.clip(np.exp(8.0 * (best_observed - best_possible)), 0.0, 1.0))


def load_benchmark(name: str, grid_size: int) -> tuple[np.ndarray, np.ndarray, str]:
    if name == "branin_currin":
        X = make_grid(grid_size, dims=2)
        return X, branin_currin(X), "branin_currin_interaction_efficiency"
    if name == "dtlz2":
        X = make_grid(grid_size, dims=3)
        return X, dtlz2(X), "dtlz2_interaction_efficiency"
    raise ValueError(f"Unknown benchmark: {name}")


def fit_gps(X_obs: np.ndarray, Y_obs: np.ndarray, seed: int) -> list[GaussianProcessRegressor]:
    gps = []
    for j in range(Y_obs.shape[1]):
        kernel = ConstantKernel(1.0, constant_value_bounds="fixed") * Matern(length_scale=np.ones(X_obs.shape[1]) * 0.25, nu=2.5) + WhiteKernel(1e-5)
        gp = GaussianProcessRegressor(kernel=kernel, normalize_y=True, alpha=1e-6, random_state=seed, optimizer=None)
        gp.fit(X_obs, Y_obs[:, j])
        gps.append(gp)
    return gps


def gp_predict(gps: list[GaussianProcessRegressor], X: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    mus, stds = [], []
    for gp in gps:
        mu, std = gp.predict(X, return_std=True)
        mus.append(mu)
        stds.append(std)
    return np.column_stack(mus), np.column_stack(stds)


def sample_alpha(rng: np.random.Generator, alpha_h_mu: np.ndarray, alpha_s_mu: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    h = np.clip(rng.normal(alpha_h_mu, 0.04), 0.0, 0.93)
    s = np.clip(rng.normal(alpha_s_mu, 0.04), h + 0.05, 1.0)
    return h, s


def choose_dense(
    X: np.ndarray,
    gps: list[GaussianProcessRegressor],
    rng: np.random.Generator,
    lambda_particles: np.ndarray,
    lambda_weights: np.ndarray,
    alpha_h_mu: np.ndarray,
    alpha_s_mu: np.ndarray,
    unavailable: set[int],
    t: int,
) -> int:
    available = np.ones(len(X), dtype=bool)
    if unavailable:
        available[list(unavailable)] = False
    if not np.any(available):
        raise RuntimeError("No unobserved candidates remain for dense Active-MoSH sampling.")

    lam = lambda_particles[rng.choice(len(lambda_particles), p=lambda_weights)]
    alpha_h, alpha_s = sample_alpha(rng, alpha_h_mu, alpha_s_mu)
    mu, std = gp_predict(gps, X)
    beta_t = np.sqrt(0.125 * np.log(2 * t + 1))
    optimistic_y = np.clip(mu + np.sqrt(beta_t) * std, 0.0, 1.0)
    scores = scalarize(soft_hard_utility(optimistic_y, alpha_h, alpha_s), lam)
    scores[~available] = -np.inf
    return int(np.argmax(scores))


def sparse_query(Y: np.ndarray, dense_idx: list[int], particles: np.ndarray, weights: np.ndarray, alpha_h: np.ndarray, alpha_s: np.ndarray, k: int) -> list[int]:
    chosen: list[int] = []
    candidate_scores = []
    util = soft_hard_utility(Y[dense_idx], alpha_h, alpha_s)
    for lam in particles:
        scores = scalarize(util, lam)
        shifted = scores - np.min(scores)
        candidate_scores.append(shifted / max(np.ptp(scores), 1e-9))
    candidate_scores = np.asarray(candidate_scores)
    for _ in range(min(k, len(dense_idx))):
        best_i, best_value = None, -np.inf
        for local_i, global_i in enumerate(dense_idx):
            if global_i in chosen:
                continue
            selected_locals = [dense_idx.index(c) for c in chosen] + [local_i]
            coverage = np.max(candidate_scores[:, selected_locals], axis=1)
            robust_value = 0.5 * np.min(coverage) + 0.5 * np.average(coverage, weights=weights)
            if robust_value > best_value:
                best_i, best_value = global_i, robust_value
        if best_i is not None:
            chosen.append(best_i)
    return chosen


def pl_log_likelihood(ranking: list[int], Y: np.ndarray, lam: np.ndarray, alpha_h: np.ndarray, alpha_s: np.ndarray) -> float:
    scores = scalarize(soft_hard_utility(Y[ranking], alpha_h, alpha_s), lam)
    ll = 0.0
    for j in range(len(scores)):
        ll += scores[j] - logsumexp(scores[j:])
    return float(ll)


def mh_update(
    rng: np.random.Generator,
    particles: np.ndarray,
    weights: np.ndarray,
    ranking: list[int],
    Y: np.ndarray,
    alpha_h: np.ndarray,
    alpha_s: np.ndarray,
    steps: int,
) -> tuple[np.ndarray, np.ndarray]:
    current = particles[rng.choice(len(particles), p=weights)]
    current_ll = pl_log_likelihood(ranking, Y, current, alpha_h, alpha_s)
    samples = []
    for _ in range(steps + 20):
        proposal = rng.dirichlet(np.maximum(current * 35.0, 0.2))
        proposal_ll = pl_log_likelihood(ranking, Y, proposal, alpha_h, alpha_s)
        if np.log(rng.uniform()) < proposal_ll - current_ll:
            current, current_ll = proposal, proposal_ll
        samples.append(current.copy())
    new_particles = np.asarray(samples[20:])
    new_weights = np.ones(len(new_particles)) / len(new_particles)
    return new_particles, new_weights


def simulate_bound_feedback(
    rng: np.random.Generator,
    query: list[int],
    Y: np.ndarray,
    y_star: np.ndarray,
    alpha_h: np.ndarray,
    alpha_s: np.ndarray,
    tmosh: bool,
) -> tuple[np.ndarray, np.ndarray, int, str, list[int]]:
    query_y = Y[query]
    outside = y_star < alpha_h
    if np.any(outside):
        dim = int(np.argmin(y_star - alpha_h))
        ref = query[int(np.argmin(np.linalg.norm(query_y - y_star, axis=1)))]
        bound_type = "hard"
        base = 0.4
        target = y_star[dim] - 0.04
    else:
        gaps = np.minimum(y_star - alpha_h, alpha_s - y_star)
        dim = int(np.argmax(np.abs(gaps)))
        ref = query[int(np.argmax(np.linalg.norm(query_y - y_star, axis=1)))]
        if alpha_s[dim] - alpha_h[dim] < 0.12:
            bound_type = "soft"
            base = 0.3
            target = min(1.0, y_star[dim] + 0.03)
        else:
            bound_type = "hard"
            base = 0.4
            target = max(0.0, y_star[dim] - 0.06)

    multiplier = 1.05 if tmosh else 1.0
    noisy_step = np.clip(rng.normal(abs(target - (alpha_h if bound_type == "hard" else alpha_s)[dim]), 0.03), 0.01, base) * multiplier
    new_h = alpha_h.copy()
    new_s = alpha_s.copy()
    if bound_type == "hard":
        direction = np.sign(target - alpha_h[dim])
        new_h[dim] = np.clip(alpha_h[dim] + direction * noisy_step, 0.0, new_s[dim] - 0.05)
        adjusted_value = new_h[dim]
    else:
        direction = np.sign(target - alpha_s[dim])
        new_s[dim] = np.clip(alpha_s[dim] + direction * noisy_step, new_h[dim] + 0.05, 1.0)
        adjusted_value = new_s[dim]

    ranking = sorted(query, key=lambda idx: abs(Y[idx, dim] - adjusted_value))
    return new_h, new_s, dim, bound_type, ranking


def tmosh_adjacent(
    X: np.ndarray,
    Y: np.ndarray,
    gps: list[GaussianProcessRegressor],
    observed: set[int],
    alpha_h: np.ndarray,
    alpha_s: np.ndarray,
    current_best_idx: int,
    relax_dim: int,
) -> int | None:
    mu, std = gp_predict(gps, X)
    best = Y[current_best_idx]
    feasible = np.all(soft_hard_utility(mu, alpha_h, alpha_s) >= 0.0, axis=1)
    relaxed_h = alpha_h.copy()
    relaxed_h[relax_dim] = max(0.0, relaxed_h[relax_dim] - 0.05)
    feasible |= np.all(soft_hard_utility(mu, relaxed_h, alpha_s) >= 0.0, axis=1)
    candidates = np.where(feasible)[0]
    if len(candidates) == 0:
        return None
    z = (mu[candidates, relax_dim] - best[relax_dim]) / np.maximum(std[candidates, relax_dim], 1e-9)
    phi = np.exp(-0.5 * z**2) / np.sqrt(2.0 * np.pi)
    ei = (mu[candidates, relax_dim] - best[relax_dim]) * ndtr(z) + std[candidates, relax_dim] * phi
    for idx in observed:
        ei[candidates == idx] = -np.inf
    best_local = int(np.argmax(ei))
    if not np.isfinite(ei[best_local]) or ei[best_local] <= 0.0:
        return None
    return int(candidates[best_local])


def run_trial(seed: int, cfg: Config, variant: str) -> dict:
    rng = np.random.default_rng(seed)
    X, Y, _ = load_benchmark(cfg.benchmark, cfg.grid_size)
    objective_dim = Y.shape[1]
    alpha_h_star = rng.uniform(0.05, 0.45, size=objective_dim)
    alpha_s_star = rng.uniform(alpha_h_star + 0.30, 0.98, size=objective_dim)
    u = np.maximum(rng.normal(alpha_s_star, np.abs(alpha_s_star - alpha_h_star) / 3.0), 0.05)
    lambda_star = u / np.sum(u)
    ideal_idx = int(np.argmax(scalarize(soft_hard_utility(Y, alpha_h_star, alpha_s_star), lambda_star)))
    y_star = Y[ideal_idx]

    init_idx = list(rng.choice(len(X), size=cfg.initial_points, replace=False))
    observed = set(init_idx)
    all_seen = init_idx.copy()
    alpha_h = np.clip(alpha_h_star + rng.normal(0.08, 0.08, size=objective_dim), 0.0, 0.75)
    alpha_s = np.clip(alpha_s_star + rng.normal(-0.05, 0.08, size=objective_dim), alpha_h + 0.12, 1.0)
    particles = rng.dirichlet(np.ones(objective_dim), size=cfg.lambda_particles)
    weights = np.ones(cfg.lambda_particles) / cfg.lambda_particles
    history = [{"unit": 0, "ratio": utility_ratio(Y, all_seen, lambda_star, alpha_h_star, alpha_s_star)}]

    unit_cost = 2 if variant in {"active_mosh", "active_t_mosh"} else 1
    unit_budget = cfg.interactions * 2
    rounds = int(np.ceil(unit_budget / unit_cost))

    for m in range(1, rounds + 1):
        if variant == "random":
            available = np.setdiff1d(np.arange(len(X)), np.fromiter(observed, dtype=int), assume_unique=False)
            if len(available) < cfg.query_size:
                available = np.arange(len(X))
            query = list(rng.choice(available, size=cfg.query_size, replace=False))
        elif variant == "pairwise":
            available = np.setdiff1d(np.arange(len(X)), np.fromiter(observed, dtype=int), assume_unique=False)
            if len(available) < 2:
                available = np.arange(len(X))
            query = list(rng.choice(available, size=2, replace=False))
        else:
            gps = fit_gps(X[list(observed)], Y[list(observed)], seed + m)
            dense = []
            for t in range(1, cfg.dense_steps + 1):
                if len(observed) >= len(X):
                    break
                idx = choose_dense(X, gps, rng, particles, weights, alpha_h, alpha_s, observed, t + m * 100)
                dense.append(idx)
                observed.add(idx)
                gps = fit_gps(X[list(observed)], Y[list(observed)], seed + m + t)
            query = sparse_query(Y, dense, particles, weights, alpha_h, alpha_s, cfg.query_size)

        for idx in query:
            observed.add(idx)
            all_seen.append(idx)

        if variant == "pairwise":
            noisy = scalarize(soft_hard_utility(Y[query], alpha_h_star, alpha_s_star), lambda_star) + rng.normal(0, 0.02, size=len(query))
            ranking = [query[int(np.argmax(noisy))], query[int(np.argmin(noisy))]]
            particles, weights = mh_update(rng, particles, weights, ranking, Y, alpha_h_star, alpha_s_star, cfg.mh_steps)
        elif variant == "random":
            pass
        else:
            alpha_h_new, alpha_s_new, dim, _, ranking = simulate_bound_feedback(
                rng, query, Y, y_star, alpha_h, alpha_s, variant == "active_t_mosh"
            )
            alpha_h = 0.65 * alpha_h + 0.35 * alpha_h_new
            alpha_s = 0.65 * alpha_s + 0.35 * alpha_s_new
            particles, weights = mh_update(rng, particles, weights, ranking, Y, alpha_h, alpha_s, cfg.mh_steps)
            if variant == "active_t_mosh":
                gps = fit_gps(X[list(observed)], Y[list(observed)], seed + 1000 + m)
                current_best = max(all_seen, key=lambda idx: scalarize(soft_hard_utility(Y[[idx]], alpha_h, alpha_s), np.average(particles, axis=0, weights=weights))[0])
                adj = tmosh_adjacent(X, Y, gps, observed, alpha_h, alpha_s, current_best, dim)
                if adj is not None:
                    observed.add(adj)
                    all_seen.append(adj)

        units = min(unit_budget, unit_cost * m)
        history.append({"unit": units, "ratio": utility_ratio(Y, all_seen, lambda_star, alpha_h_star, alpha_s_star)})

    return {
        "seed": seed,
        "variant": variant,
        "final_ratio": history[-1]["ratio"],
        "auc": float(np.trapz([p["ratio"] for p in history], [p["unit"] for p in history])),
        "best_possible_ratio": 1.0,
        "total_evaluations": len(observed),
        "interaction_units": float(history[-1]["unit"]),
        "history": history,
    }


def summarize(trials: list[dict]) -> dict:
    ratios = np.asarray([t["final_ratio"] for t in trials], dtype=float)
    aucs = np.asarray([t["auc"] for t in trials], dtype=float)
    evals = np.asarray([t["total_evaluations"] for t in trials], dtype=float)
    units = np.asarray([t["interaction_units"] for t in trials], dtype=float)
    return {
        "shf_utility_ratio": float(np.mean(ratios)),
        "shf_utility_ratio_stderr": float(np.std(ratios, ddof=1) / np.sqrt(len(ratios))) if len(ratios) > 1 else 0.0,
        "auc_utility_ratio": float(np.mean(aucs)),
        "low_tail_utility_ratio": float(np.quantile(ratios, 0.25)),
        "total_evaluations": float(np.mean(evals)),
        "interaction_units": float(np.mean(units)),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default=Config.output)
    parser.add_argument("--seeds", type=int, default=Config.seeds)
    parser.add_argument("--grid-size", type=int, default=Config.grid_size)
    parser.add_argument("--interactions", type=int, default=Config.interactions)
    parser.add_argument("--dense-steps", type=int, default=Config.dense_steps)
    parser.add_argument("--query-size", type=int, default=Config.query_size)
    parser.add_argument("--benchmark", choices=["branin_currin", "dtlz2"], default=Config.benchmark)
    args = parser.parse_args()
    cfg = Config(output=args.output, seeds=args.seeds, grid_size=args.grid_size, interactions=args.interactions, dense_steps=args.dense_steps, query_size=args.query_size, benchmark=args.benchmark)
    variants = ["active_mosh", "active_t_mosh", "pairwise", "random"]
    all_trials = {name: [run_trial(10_000 + i, cfg, name) for i in range(cfg.seeds)] for name in variants}
    _, _, experiment_name = load_benchmark(cfg.benchmark, cfg.grid_size)
    payload = {
        "experiment": experiment_name,
        "config": cfg.__dict__,
        "summaries": {name: summarize(trials) for name, trials in all_trials.items()},
        "trials": all_trials,
    }
    out = Path(cfg.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, indent=2))


if __name__ == "__main__":
    main()
