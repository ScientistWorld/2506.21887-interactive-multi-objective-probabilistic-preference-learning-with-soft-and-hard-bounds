"""Active-MoSH and Active-T-MoSH as interactive policies (paper Sections 3-4).

Per feedback iteration m (2 interaction units each):

1. Active-MoSH-Dense (Algorithm 1): T GP-UCB steps; each samples a preference
   vector lambda_t from the Plackett-Luce/Metropolis-Hastings posterior and
   soft/hard bounds alpha_t from the Gaussian bounds posterior, maximises the
   SHF-scalarised UCB acquisition over the candidates, and evaluates it.
2. MoSH-Sparse (Algorithm 2, SATURATE / greedy partial cover) picks k query
   points from the dense set that robustly cover sampled preferences.
3. (Active-T-MoSH only) T-MoSH sensitivity analysis (Eq. 9): expected
   improvement in an objective under a relaxed hard bound of another, solved
   10 times with bounds sampled from the posterior; evaluated proposals that
   violate the bounds or do not beat the current best are filtered out, the
   best survivor is displayed next to the query.
4. The decision-maker adjusts one soft or hard bound. The adjustment becomes a
   ranking of the displayed points by distance to the new bound value in the
   adjusted objective; the preference posterior (Eq. 3) is re-sampled with
   Metropolis-Hastings (Dirichlet proposals, 20 burn-in steps) over the
   Plackett-Luce likelihood (Eq. 5) of all rankings so far. The bounds
   posterior is centred on the decision-maker's stated bounds with a fixed
   covariance (Section 2.2).

Run as a policy:  python method/active_mosh.py --variant active_t_mosh
"""

from __future__ import annotations

import argparse
import math
from dataclasses import dataclass, field

import numpy as np
from scipy.linalg import cho_solve, cholesky, solve_triangular
from scipy.spatial.distance import cdist
from scipy.special import gammaln, logsumexp, ndtr

from data.protocol import EpisodeClient, serve
from data.utility import chebyshev, chebyshev_floor, shf_utility


@dataclass
class Settings:
    tmosh: bool = False
    dense_steps: int = 20
    query_size: int = 5
    lambda_particles: int = 100
    sparse_lambdas: int = 40
    mh_burn_in: int = 20
    mh_concentration: float = 50.0
    bound_sigma: float = 0.05
    lengthscale: float = 0.25
    tmosh_solves: int = 10
    tmosh_evaluations: int = 3
    tmosh_epsilon: float = 0.1
    # Ablations and variants (defaults = the paper's method).
    preference_learning: bool = True
    bound_updates: bool = True
    random_queries: bool = False
    pl_temperature: float = 1.0
    trend_bounds: bool = False
    gp_hyperopt: bool = False
    max_rounds: int = 1000
    seed_offset: int = 0
    full_pool: bool = False          # sparse step over every evaluated, not yet displayed point
    fill_display: bool = False       # use the sixth display slot when T-MoSH finds nothing


# ---------------------------------------------------------------------------
# Gaussian process surrogate (Matern 5/2, shared inputs for all objectives)
# ---------------------------------------------------------------------------

def matern52(dist: np.ndarray, lengthscale: float) -> np.ndarray:
    r = math.sqrt(5.0) * dist / lengthscale
    return (1.0 + r + r * r / 3.0) * np.exp(-r)


class GPModel:
    def __init__(self, X: np.ndarray, lengthscale: float):
        self.D = cdist(X, X)
        self.set_lengthscale(lengthscale)

    def set_lengthscale(self, lengthscale: float) -> None:
        self.lengthscale = lengthscale
        self.K = matern52(self.D, lengthscale)

    def fit(self, idx: list[int], Y: np.ndarray) -> None:
        self.idx = np.asarray(idx, dtype=int)
        self.y_mean = Y.mean(axis=0)
        std = Y.std(axis=0)
        self.y_std = np.where(std > 1e-9, std, 1.0)
        Z = (Y - self.y_mean) / self.y_std
        K = self.K[np.ix_(self.idx, self.idx)]
        for jitter in (1e-6, 1e-5, 1e-4, 1e-3):
            try:
                self.chol = cholesky(K + jitter * np.eye(len(self.idx)), lower=True)
                break
            except np.linalg.LinAlgError:
                continue
        self.alpha = cho_solve((self.chol, True), Z)

    def predict(self) -> tuple[np.ndarray, np.ndarray]:
        Ks = self.K[:, self.idx]
        mu = Ks @ self.alpha * self.y_std + self.y_mean
        v = solve_triangular(self.chol, Ks.T, lower=True)
        var = np.clip(1.0 - np.sum(v * v, axis=0), 1e-12, None)
        sd = np.sqrt(var)[:, None] * self.y_std[None, :]
        return mu, sd

    def log_marginal_likelihood(self, idx: list[int], Y: np.ndarray, lengthscale: float) -> float:
        idx = np.asarray(idx, dtype=int)
        std = Y.std(axis=0)
        Z = (Y - Y.mean(axis=0)) / np.where(std > 1e-9, std, 1.0)
        K = matern52(self.D[np.ix_(idx, idx)], lengthscale) + 1e-6 * np.eye(len(idx))
        try:
            chol = cholesky(K, lower=True)
        except np.linalg.LinAlgError:
            return -np.inf
        alpha = cho_solve((chol, True), Z)
        return float(-0.5 * np.sum(Z * alpha) - Z.shape[1] * np.sum(np.log(np.diag(chol))))


# ---------------------------------------------------------------------------
# Preference posterior: Plackett-Luce likelihood + Metropolis-Hastings
# ---------------------------------------------------------------------------

def pl_log_likelihood(lam: np.ndarray, history: list[tuple[np.ndarray, np.ndarray, np.ndarray]],
                      temperature: float) -> float:
    total = 0.0
    for Y_ranked, hard, soft in history:
        s = temperature * chebyshev(shf_utility(Y_ranked, hard, soft, below_hard="linear"), lam)
        for j in range(len(s) - 1):
            total += s[j] - logsumexp(s[j:])
    return total


def dirichlet_logpdf(x: np.ndarray, a: np.ndarray) -> float:
    return float(gammaln(np.sum(a)) - np.sum(gammaln(a)) + np.sum((a - 1.0) * np.log(x)))


def metropolis_hastings(rng: np.random.Generator, history, start: np.ndarray, n_keep: int,
                        burn_in: int, concentration: float, temperature: float) -> np.ndarray:
    current = start / np.sum(start)
    current_lp = pl_log_likelihood(current, history, temperature)  # uniform Dirichlet prior
    samples = []
    for step in range(burn_in + n_keep):
        a_fwd = concentration * current + 1.0
        proposal = np.clip(rng.dirichlet(a_fwd), 1e-12, None)
        proposal /= np.sum(proposal)
        a_bwd = concentration * proposal + 1.0
        proposal_lp = pl_log_likelihood(proposal, history, temperature)
        log_accept = (proposal_lp - current_lp
                      + dirichlet_logpdf(current, a_bwd) - dirichlet_logpdf(proposal, a_fwd))
        if math.log(rng.uniform()) < log_accept:
            current, current_lp = proposal, proposal_lp
        if step >= burn_in:
            samples.append(current.copy())
    return np.asarray(samples)


# ---------------------------------------------------------------------------
# MoSH-Sparse (SATURATE with greedy partial cover)
# ---------------------------------------------------------------------------

def coverage_matrix(Y_dense: np.ndarray, lambdas: np.ndarray, hard: np.ndarray, soft: np.ndarray) -> np.ndarray:
    """F[i, j] = SHF utility ratio of dense point j for preference i (relative to the dense set)."""
    exact = chebyshev(shf_utility(Y_dense[None, :, :], hard, soft), lambdas[:, None, :])
    floor = chebyshev_floor(lambdas)[:, None]
    gain = exact - floor
    best = np.max(gain, axis=1, keepdims=True)
    F = np.where(np.isfinite(gain), gain, 0.0) / np.where(best > 1e-12, best, 1.0)
    F = np.clip(F, 0.0, 1.0)
    no_feasible = ~(best[:, 0] > 1e-12)
    if np.any(no_feasible):
        soft_scores = chebyshev(shf_utility(Y_dense[None, :, :], hard, soft, below_hard="linear"),
                                lambdas[no_feasible][:, None, :])
        lo = soft_scores.min(axis=1, keepdims=True)
        hi = soft_scores.max(axis=1, keepdims=True)
        F[no_feasible] = (soft_scores - lo) / np.maximum(hi - lo, 1e-12)
    return F


def greedy_partial_cover(F: np.ndarray, q: float, limit: int) -> list[int]:
    chosen: list[int] = []
    cover = np.zeros(F.shape[0])
    while np.mean(np.minimum(cover, q)) < q - 1e-9 and len(chosen) <= limit:
        gains = np.mean(np.minimum(np.maximum(cover[:, None], F), q), axis=0)
        gains[chosen] = -np.inf
        j = int(np.argmax(gains))
        if not np.isfinite(gains[j]) or gains[j] <= np.mean(np.minimum(cover, q)) + 1e-12:
            break
        chosen.append(j)
        cover = np.maximum(cover, F[:, j])
    return chosen


def mosh_sparse(F: np.ndarray, k: int) -> list[int]:
    n = F.shape[1]
    if n <= k:
        return list(range(n))
    q_lo, q_hi = 0.0, float(np.min(np.max(F, axis=1)))
    best: list[int] = []
    while q_hi - q_lo > 1e-3:
        q = 0.5 * (q_lo + q_hi)
        chosen = greedy_partial_cover(F, q, k)
        cover = np.max(F[:, chosen], axis=1) if chosen else np.zeros(F.shape[0])
        if len(chosen) <= k and np.min(cover) >= q - 1e-9:
            q_lo, best = q, chosen
        else:
            q_hi = q
    # Fill remaining slots by expected coverage (diminishing returns).
    while len(best) < k:
        cover = np.max(F[:, best], axis=1) if best else np.zeros(F.shape[0])
        gains = np.mean(np.maximum(cover[:, None], F), axis=0)
        gains[best] = -np.inf
        best.append(int(np.argmax(gains)))
    return best


# ---------------------------------------------------------------------------
# Policy
# ---------------------------------------------------------------------------

@dataclass
class State:
    particles: np.ndarray
    history: list = field(default_factory=list)
    last_hard_delta: np.ndarray | None = None
    last_soft_delta: np.ndarray | None = None


class ActiveMoSH:
    def __init__(self, settings: Settings):
        self.cfg = settings

    # -- bounds posterior ------------------------------------------------------
    def bounds_mean(self, ep: EpisodeClient, st: State) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        if self.cfg.bound_updates:
            hard, soft = ep.hard.copy(), ep.soft.copy()
        else:
            hard, soft = ep.initial_hard.copy(), ep.initial_soft.copy()
        sig_h = np.full(ep.L, self.cfg.bound_sigma)
        sig_s = np.full(ep.L, self.cfg.bound_sigma)
        if self.cfg.trend_bounds and st.last_hard_delta is not None:
            hard = hard + 0.5 * st.last_hard_delta
            soft = soft + 0.5 * st.last_soft_delta
            sig_h = np.sqrt(sig_h ** 2 + (0.5 * st.last_hard_delta) ** 2)
            sig_s = np.sqrt(sig_s ** 2 + (0.5 * st.last_soft_delta) ** 2)
        return hard, soft, sig_h, sig_s

    def sample_bounds(self, rng, ep, st) -> tuple[np.ndarray, np.ndarray]:
        hard, soft, sig_h, sig_s = self.bounds_mean(ep, st)
        h = np.clip(rng.normal(hard, sig_h), 0.0, 0.98)
        s = np.clip(rng.normal(soft, sig_s), h + 0.02, 1.0)
        return h, s

    def stated_bounds(self, ep, st) -> tuple[np.ndarray, np.ndarray]:
        hard, soft, _, _ = self.bounds_mean(ep, st)
        hard = np.clip(hard, 0.0, 0.98)
        return hard, np.clip(soft, hard + 0.02, 1.0)

    def lambda_sample(self, rng, st) -> np.ndarray:
        return st.particles[rng.integers(len(st.particles))]

    # -- step 1: dense set -----------------------------------------------------------
    def dense_set(self, ep, st, gp, rng, n_steps: int) -> list[int]:
        dense: list[int] = []
        if n_steps <= 0:
            return dense
        mask = np.zeros(ep.n, dtype=bool)
        mask[ep.evaluated] = True
        if self.cfg.random_queries:
            pool = np.flatnonzero(~mask)
            pick = rng.choice(pool, size=min(self.cfg.query_size, n_steps, len(pool)), replace=False)
            ep.evaluate(pick)
            return [int(i) for i in pick]
        gp.fit(ep.evaluated, ep.Y(ep.evaluated))
        for t in range(1, n_steps + 1):
            if ep.evaluations_left <= 0 or mask.all():
                break
            lam = self.lambda_sample(rng, st)
            h, s = self.sample_bounds(rng, ep, st)
            mu, sd = gp.predict()
            beta_t = math.sqrt(0.125 * math.log(2 * t + 1))
            ucb = mu + math.sqrt(beta_t) * sd
            acq = chebyshev(shf_utility(ucb, h, s, below_hard="linear"), lam)
            acq[mask] = -np.inf
            x = int(np.argmax(acq))
            ep.evaluate([x])
            mask[x] = True
            dense.append(x)
            gp.fit(ep.evaluated, ep.Y(ep.evaluated))
        return dense

    # -- step 2: sparse query -------------------------------------------------------
    def sparse_query(self, ep, st, rng, dense: list[int]) -> list[int]:
        k = self.cfg.query_size
        hard, soft = self.stated_bounds(ep, st)
        if self.cfg.random_queries:
            return dense[:k]
        pool = list(dense)
        if self.cfg.full_pool:
            shown = set(ep.displayed)
            pool += [i for i in ep.evaluated if i not in shown and i not in set(dense)]
        if len(pool) < k:  # budget exhausted: top up with the best evaluated, not yet displayed points
            lam_bar = np.mean(st.particles, axis=0)
            rest = [i for i in ep.evaluated if i not in pool and i not in ep.displayed] or \
                   [i for i in ep.evaluated if i not in pool]
            score = chebyshev(shf_utility(ep.Y(rest), hard, soft, below_hard="linear"), lam_bar)
            pool += [rest[j] for j in np.argsort(-score)[: k - len(pool)]]
        lam_idx = rng.integers(len(st.particles), size=self.cfg.sparse_lambdas)
        F = coverage_matrix(ep.Y(pool), st.particles[lam_idx], hard, soft)
        chosen = mosh_sparse(F, k)
        self.extra = None
        rest = [j for j in range(len(pool)) if j not in chosen]
        if rest:
            cover = np.max(F[:, chosen], axis=1)
            gains = np.mean(np.maximum(cover[:, None], F[:, rest]), axis=0)
            self.extra = pool[rest[int(np.argmax(gains))]]
        return [pool[j] for j in chosen]

    # -- step 3: T-MoSH sensitivity point -------------------------------------------
    def sensitivity_point(self, ep, st, gp, rng, query: list[int]) -> list[int]:
        hard, soft = self.stated_bounds(ep, st)
        lam_bar = np.mean(st.particles, axis=0)
        seen = list(dict.fromkeys(ep.displayed + query)) or ep.evaluated
        best_idx = seen[int(np.argmax(chebyshev(shf_utility(ep.Y(seen), hard, soft, below_hard="linear"), lam_bar)))]
        y_best = ep.values[best_idx]
        gp.fit(ep.evaluated, ep.Y(ep.evaluated))
        mu, sd = gp.predict()
        mask = np.zeros(ep.n, dtype=bool)
        mask[ep.evaluated] = True
        proposals: dict[int, tuple[float, int, int]] = {}
        L = ep.L
        for rep in range(self.cfg.tmosh_solves):
            h, _ = self.sample_bounds(rng, ep, st)
            perturbed = rep % L
            target = int(rng.choice([j for j in range(L) if j != perturbed]))
            relaxed = h.copy()
            relaxed[perturbed] -= self.cfg.tmosh_epsilon
            feasible = np.all(mu >= relaxed, axis=1) & ~mask
            if not np.any(feasible):
                continue
            z = (mu[:, target] - y_best[target]) / sd[:, target]
            ei = (mu[:, target] - y_best[target]) * ndtr(z) + sd[:, target] * np.exp(-0.5 * z * z) / math.sqrt(2 * math.pi)
            ei[~feasible] = -np.inf
            j = int(np.argmax(ei))
            if ei[j] > 1e-9 and ei[j] > proposals.get(j, (-np.inf,))[0]:
                proposals[j] = (float(ei[j]), target, perturbed)
        if not proposals:
            return []
        ranked = sorted(proposals.items(), key=lambda kv: -kv[1][0])[: self.cfg.tmosh_evaluations]
        ranked = ranked[: max(0, ep.evaluations_left)]
        if not ranked:
            return []
        ep.evaluate([j for j, _ in ranked])
        survivors = []
        for j, (_, target, perturbed) in ranked:
            y = ep.values[j]
            others = [l for l in range(L) if l != perturbed]
            ok = np.all(y[others] >= hard[others]) and y[perturbed] >= hard[perturbed] - self.cfg.tmosh_epsilon
            improvement = y[target] - y_best[target]
            if ok and improvement > 0 and j not in query:
                survivors.append((improvement, j))
        if not survivors:
            return []
        return [max(survivors)[1]]

    # -- step 4: feedback interpretation ------------------------------------------------
    def update(self, ep, st, rng, reply: dict, hard_before, soft_before) -> None:
        displayed = reply["displayed"]
        dim = int(reply["objective"])
        value = float(reply["value"])
        Yd = ep.Y(displayed)
        order = np.argsort(np.abs(Yd[:, dim] - value), kind="stable")
        if self.cfg.bound_updates:
            st.last_hard_delta = ep.hard - hard_before
            st.last_soft_delta = ep.soft - soft_before
        if not self.cfg.preference_learning or len(displayed) < 2:
            return
        hard, soft = (ep.hard.copy(), ep.soft.copy()) if self.cfg.bound_updates else (ep.initial_hard, ep.initial_soft)
        st.history.append((Yd[order], hard, soft))
        st.particles = metropolis_hastings(
            rng, st.history, np.mean(st.particles, axis=0), self.cfg.lambda_particles,
            self.cfg.mh_burn_in, self.cfg.mh_concentration, self.cfg.pl_temperature)

    def maybe_fit_lengthscale(self, ep, gp) -> None:
        if not self.cfg.gp_hyperopt:
            return
        idx = ep.evaluated
        Y = ep.Y(idx)
        grid = [0.08, 0.12, 0.16, 0.2, 0.25, 0.3, 0.4, 0.5]
        scores = [gp.log_marginal_likelihood(idx, Y, ls) for ls in grid]
        best = grid[int(np.argmax(scores))]
        if best != gp.lengthscale:
            gp.set_lengthscale(best)

    # -- episode -------------------------------------------------------------------
    def run_episode(self, ep: EpisodeClient) -> None:
        cfg = self.cfg
        rng = np.random.default_rng([ep.rng_seed, cfg.seed_offset])
        st = State(particles=rng.dirichlet(np.ones(ep.L), size=cfg.lambda_particles))
        gp = GPModel(ep.X, cfg.lengthscale)
        cost = int(ep.costs["bounds"])
        rounds = min(ep.units_left // cost, cfg.max_rounds)
        reserve = cfg.tmosh_evaluations if cfg.tmosh else 0
        for m in range(rounds):
            rounds_left = rounds - m
            per_round = ep.evaluations_left // rounds_left
            n_dense = min(cfg.dense_steps, max(0, per_round - reserve))
            self.maybe_fit_lengthscale(ep, gp)
            dense = self.dense_set(ep, st, gp, rng, n_dense)
            query = self.sparse_query(ep, st, rng, dense)
            sensitivity = self.sensitivity_point(ep, st, gp, rng, query) if cfg.tmosh else []
            if cfg.fill_display and not sensitivity and getattr(self, "extra", None) is not None:
                sensitivity = [self.extra]
            hard_before, soft_before = ep.hard.copy(), ep.soft.copy()
            reply = ep.query("bounds", query, sensitivity)
            self.update(ep, st, rng, reply, hard_before, soft_before)
        ep.finish()


VARIANTS = {
    "active_mosh": {},
    "active_t_mosh": {"tmosh": True},
}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--variant", choices=sorted(VARIANTS), default="active_t_mosh")
    parser.add_argument("--dense-steps", type=int)
    parser.add_argument("--bound-sigma", type=float)
    parser.add_argument("--pl-temperature", type=float)
    parser.add_argument("--max-rounds", type=int)
    parser.add_argument("--seed-offset", type=int)
    parser.add_argument("--no-preference-learning", action="store_true")
    parser.add_argument("--no-bound-updates", action="store_true")
    parser.add_argument("--random-queries", action="store_true")
    parser.add_argument("--trend-bounds", action="store_true")
    parser.add_argument("--gp-hyperopt", action="store_true")
    parser.add_argument("--full-pool", action="store_true")
    parser.add_argument("--fill-display", action="store_true")
    args = parser.parse_args()
    settings = Settings(**VARIANTS[args.variant])
    for name in ("dense_steps", "bound_sigma", "pl_temperature", "max_rounds", "seed_offset"):
        value = getattr(args, name)
        if value is not None:
            setattr(settings, name, value)
    settings.preference_learning = not args.no_preference_learning
    settings.bound_updates = not args.no_bound_updates
    settings.random_queries = args.random_queries
    settings.trend_bounds = args.trend_bounds
    settings.gp_hyperopt = args.gp_hyperopt
    settings.full_pool = args.full_pool
    settings.fill_display = args.fill_display
    serve(ActiveMoSH(settings).run_episode)


if __name__ == "__main__":
    main()
