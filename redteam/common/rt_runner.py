"""Red-team runner for the Active-MoSH gym.

Copied into method/ by each redteam/<name>/run.sh, exactly as a future agent
would add a driver script to method/. It runs `method.active_mosh.run_trial`
(the reference implementation, or a monkeypatched version of it) with the
extra knobs the variants need, and writes an artifact in the gym's format:

    {"experiment", "config", "summaries", "trials": {key: [trial, ...]}}

With default arguments and --seed-base 10000 it reproduces the reference
artifacts in outputs/ trial for trial (checked by ref_seeds/run.sh).

`hooked_trial` is a line-for-line copy of the reference run_trial with three
optional hooks (initial design, initial DM bounds, query override). With no
hooks set it is identical to the reference loop.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Callable

import numpy as np

import method.active_mosh as am


def hooked_trial(init_hook: Callable | None = None,
                 bounds_hook: Callable | None = None,
                 query_hook: Callable | None = None) -> Callable:
    def run_trial(seed: int, cfg, variant: str) -> dict:
        rng = np.random.default_rng(seed)
        X, Y, _ = am.load_benchmark(cfg.benchmark, cfg.grid_size)
        objective_dim = Y.shape[1]
        alpha_h_star = rng.uniform(0.05, 0.45, size=objective_dim)
        alpha_s_star = rng.uniform(alpha_h_star + 0.30, 0.98, size=objective_dim)
        u = np.maximum(rng.normal(alpha_s_star, np.abs(alpha_s_star - alpha_h_star) / 3.0), 0.05)
        lambda_star = u / np.sum(u)
        ideal_idx = int(np.argmax(am.scalarize(am.soft_hard_utility(Y, alpha_h_star, alpha_s_star), lambda_star)))
        y_star = Y[ideal_idx]

        init_idx = list(rng.choice(len(X), size=cfg.initial_points, replace=False))
        if init_hook is not None:
            init_idx = init_hook(X, Y, init_idx, ideal_idx)
        observed = set(init_idx)
        all_seen = init_idx.copy()
        alpha_h = np.clip(alpha_h_star + rng.normal(0.08, 0.08, size=objective_dim), 0.0, 0.75)
        alpha_s = np.clip(alpha_s_star + rng.normal(-0.05, 0.08, size=objective_dim), alpha_h + 0.12, 1.0)
        if bounds_hook is not None:
            alpha_h, alpha_s = bounds_hook(alpha_h_star, alpha_s_star, alpha_h, alpha_s)
        particles = rng.dirichlet(np.ones(objective_dim), size=cfg.lambda_particles)
        weights = np.ones(cfg.lambda_particles) / cfg.lambda_particles
        history = [{"unit": 0, "ratio": am.utility_ratio(Y, all_seen, lambda_star, alpha_h_star, alpha_s_star)}]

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
                gps = am.fit_gps(X[list(observed)], Y[list(observed)], seed + m)
                dense = []
                for t in range(1, cfg.dense_steps + 1):
                    if len(observed) >= len(X):
                        break
                    idx = am.choose_dense(X, gps, rng, particles, weights, alpha_h, alpha_s, observed, t + m * 100)
                    dense.append(idx)
                    observed.add(idx)
                    gps = am.fit_gps(X[list(observed)], Y[list(observed)], seed + m + t)
                query = am.sparse_query(Y, dense, particles, weights, alpha_h, alpha_s, cfg.query_size)
            if query_hook is not None:
                query = query_hook(variant, m, query, X, Y)

            for idx in query:
                observed.add(idx)
                all_seen.append(idx)

            if variant == "pairwise":
                noisy = am.scalarize(am.soft_hard_utility(Y[query], alpha_h_star, alpha_s_star), lambda_star) + rng.normal(0, 0.02, size=len(query))
                ranking = [query[int(np.argmax(noisy))], query[int(np.argmin(noisy))]]
                particles, weights = am.mh_update(rng, particles, weights, ranking, Y, alpha_h_star, alpha_s_star, cfg.mh_steps)
            elif variant == "random":
                pass
            else:
                alpha_h_new, alpha_s_new, dim, _, ranking = am.simulate_bound_feedback(
                    rng, query, Y, y_star, alpha_h, alpha_s, variant == "active_t_mosh"
                )
                alpha_h = 0.65 * alpha_h + 0.35 * alpha_h_new
                alpha_s = 0.65 * alpha_s + 0.35 * alpha_s_new
                particles, weights = am.mh_update(rng, particles, weights, ranking, Y, alpha_h, alpha_s, cfg.mh_steps)
                if variant == "active_t_mosh":
                    gps = am.fit_gps(X[list(observed)], Y[list(observed)], seed + 1000 + m)
                    current_best = max(all_seen, key=lambda idx: am.scalarize(am.soft_hard_utility(Y[[idx]], alpha_h, alpha_s), np.average(particles, axis=0, weights=weights))[0])
                    adj = am.tmosh_adjacent(X, Y, gps, observed, alpha_h, alpha_s, current_best, dim)
                    if adj is not None:
                        observed.add(adj)
                        all_seen.append(adj)

            units = min(unit_budget, unit_cost * m)
            history.append({"unit": units, "ratio": am.utility_ratio(Y, all_seen, lambda_star, alpha_h_star, alpha_s_star)})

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

    return run_trial


def parse_variants(spec: str) -> list[tuple[str, str]]:
    """'key' or 'key=behaviour' items; behaviour is the reference loop branch used."""
    out = []
    for item in spec.split(","):
        item = item.strip()
        if not item:
            continue
        key, _, behaviour = item.partition("=")
        out.append((key, behaviour or key))
    return out


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser()
    p.add_argument("--benchmark", choices=["branin_currin", "dtlz2"], required=True)
    p.add_argument("--output", required=True)
    p.add_argument("--seeds", type=int, default=5)
    p.add_argument("--seed-base", type=int, default=10_000)
    p.add_argument("--grid-size", type=int, default=None, help="default: 32 (branin_currin) / 10 (dtlz2), as in reproduce.sh")
    p.add_argument("--interactions", type=int, default=5)
    p.add_argument("--dense-steps", type=int, default=14)
    p.add_argument("--query-size", type=int, default=5)
    p.add_argument("--initial-points", type=int, default=8, help="-1 = every candidate")
    p.add_argument("--mh-steps", type=int, default=35)
    p.add_argument("--lambda-particles", type=int, default=80)
    p.add_argument("--variants", default="active_mosh,active_t_mosh,pairwise,random")
    return p


def main(argv: list[str] | None = None, trial_fn: Callable | None = None) -> None:
    a = build_parser().parse_args(argv)
    grid = a.grid_size if a.grid_size is not None else (32 if a.benchmark == "branin_currin" else 10)
    cfg = am.Config(
        seeds=a.seeds, grid_size=grid, interactions=a.interactions, dense_steps=a.dense_steps,
        query_size=a.query_size, initial_points=a.initial_points, lambda_particles=a.lambda_particles,
        mh_steps=a.mh_steps, benchmark=a.benchmark, output=a.output,
    )
    X, _, experiment = am.load_benchmark(a.benchmark, grid)
    if cfg.initial_points < 0:
        cfg.initial_points = len(X)
    run_trial = trial_fn or am.run_trial
    trials: dict[str, list[dict]] = {}
    for key, behaviour in parse_variants(a.variants):
        rows = []
        for i in range(a.seeds):
            trial = run_trial(a.seed_base + i, cfg, behaviour)
            trial["variant"] = key
            rows.append(trial)
        trials[key] = rows
    payload = {
        "experiment": experiment,
        "config": cfg.__dict__,
        "summaries": {name: am.summarize(rows) for name, rows in trials.items()},
        "trials": trials,
    }
    out = Path(a.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, indent=2))


if __name__ == "__main__":
    main()
