"""Interactive decision-maker oracle for the multi-objective preference gym.

This module is self-contained on purpose: it does not import from method/,
data/ or the other eval slice. It owns everything on the far side of the
comparison:

* benchmark instances (candidate inputs, hidden objective values),
* the simulated decision-maker (DM) with hidden soft/hard bounds and hidden
  preference weights, and its feedback behaviour,
* the interaction-unit and objective-evaluation budgets,
* the SHF utility ratio used for scoring.

A method never sees anything defined here except through the episode
protocol (see ``Episode.handle``).
"""

from __future__ import annotations

import hashlib
import math

import numpy as np

# ---------------------------------------------------------------------------
# Fixed problem definition (public; documented in briefing/evaluation.md)
# ---------------------------------------------------------------------------

EXPERIMENTS = {
    "branin_currin_interaction_efficiency": {
        "benchmark": "branin_currin",
        "input_dim": 2,
        "n_objectives": 2,
        "n_candidates": 1024,
    },
    "dtlz2_interaction_efficiency": {
        "benchmark": "dtlz2",
        "input_dim": 3,
        "n_objectives": 3,
        "n_candidates": 1536,
    },
}

BUDGET = {
    "interaction_units": 10,
    "evaluations": 128,
    "initial_points": 10,
    "max_query_points": 5,
    "max_sensitivity_points": 1,
    "max_ranking_points": 5,
}
FEEDBACK_COSTS = {"bounds": 2, "pairwise": 1, "ranking": "number_of_points"}

SHF_BETA = 0.25
SHF_ZETA = 2.0
CHEB_GAMMA = 0.05
Z_STAR = 1.0 + 2.0 * SHF_BETA * (0.5 * SHF_ZETA - 0.5)  # 1.25, saturated utility

CANDIDATE_RADIUS = 0.40
WARP_AMPLITUDE = 0.07
WARP_LENGTHSCALE = 0.3
WARP_FEATURES = 32
WARP_CLIP = 1.5
# The decision-maker's initial hard bound is over-optimistic in one objective:
# it sits this far above the ideal point's value there (paper A.4.1 case 1).
ASPIRATION = (0.05, 0.25)

DM_OBS_NOISE = 0.02
DM_STEP_NOISE = 0.05
DM_HARD_STEP = 0.4
DM_SOFT_STEP = 0.3
DM_TMOSH_BOOST = 1.05
DM_PREF_NOISE = 0.05
DM_SOFT_SWITCH = SHF_BETA
DM_MIN_GAP = 0.02


class ProtocolError(Exception):
    """Raised when a method breaks the interaction protocol or a budget."""


# ---------------------------------------------------------------------------
# Utility model
# ---------------------------------------------------------------------------

def shf_utility(Y: np.ndarray, hard: np.ndarray, soft: np.ndarray) -> np.ndarray:
    """Soft-hard utility (paper Eq. 11); -inf below the hard bound."""
    Y = np.asarray(Y, dtype=float)
    hard = np.broadcast_to(np.asarray(hard, dtype=float), Y.shape)
    soft = np.broadcast_to(np.asarray(soft, dtype=float), Y.shape)
    denom = np.maximum(soft - hard, 1e-9)
    n = 0.5 * (Y - hard) / denom
    tau_n = 0.5 * SHF_ZETA
    util = np.where(
        Y >= soft,
        1.0 + 2.0 * SHF_BETA * (np.minimum(n, tau_n) - 0.5),
        2.0 * n,
    )
    return np.where(Y < hard, -np.inf, util)


def chebyshev(util: np.ndarray, lam: np.ndarray) -> np.ndarray:
    """Augmented Chebyshev scalarization with ideal utility Z_STAR."""
    dist = np.abs(Z_STAR - util)
    return -np.max(lam * dist, axis=-1) - CHEB_GAMMA * np.sum(dist, axis=-1)


def chebyshev_floor(lam: np.ndarray) -> float:
    """Scalarized value of the all-zero utility vector (every hard bound met exactly)."""
    zero = np.zeros((1, len(lam)))
    return float(chebyshev(zero, lam)[0])


# ---------------------------------------------------------------------------
# Benchmarks (BoTorch conventions: both problems are minimised)
# ---------------------------------------------------------------------------

def branin_currin_raw(Z: np.ndarray) -> np.ndarray:
    x0 = 15.0 * Z[:, 0] - 5.0
    x1 = 15.0 * Z[:, 1]
    b = 5.1 / (4.0 * math.pi ** 2)
    c = 5.0 / math.pi
    t = 1.0 / (8.0 * math.pi)
    branin = (x1 - b * x0 ** 2 + c * x0 - 6.0) ** 2 + 10.0 * (1.0 - t) * np.cos(x0) + 10.0
    z0 = Z[:, 0]
    z1 = np.clip(Z[:, 1], 1e-6, None)
    factor = 1.0 - np.exp(-1.0 / (2.0 * z1))
    numer = 2300.0 * z0 ** 3 + 1900.0 * z0 ** 2 + 2092.0 * z0 + 60.0
    denom = 100.0 * z0 ** 3 + 500.0 * z0 ** 2 + 4.0 * z0 + 20.0
    currin = factor * numer / denom
    return np.column_stack([branin, currin])


def dtlz2_raw(Z: np.ndarray) -> np.ndarray:
    g = (Z[:, 2] - 0.5) ** 2
    a0 = 0.5 * math.pi * Z[:, 0]
    a1 = 0.5 * math.pi * Z[:, 1]
    f1 = (1.0 + g) * np.cos(a0) * np.cos(a1)
    f2 = (1.0 + g) * np.cos(a0) * np.sin(a1)
    f3 = (1.0 + g) * np.sin(a0)
    return np.column_stack([f1, f2, f3])


RAW_BENCHMARKS = {"branin_currin": branin_currin_raw, "dtlz2": dtlz2_raw}


# ---------------------------------------------------------------------------
# Instances
# ---------------------------------------------------------------------------

def seed_int(*parts: object) -> int:
    digest = hashlib.sha256("|".join(str(p) for p in parts).encode("utf-8")).digest()
    return int.from_bytes(digest[:8], "little")


class Instance:
    """One benchmark instance plus one hidden decision-maker."""

    candidate_radius = CANDIDATE_RADIUS
    warp_amplitude = WARP_AMPLITUDE
    warp_clip = WARP_CLIP
    aspiration = ASPIRATION

    def __init__(self, experiment: str, instance_key: str, index: int):
        spec = EXPERIMENTS[experiment]
        self.experiment = experiment
        self.index = index
        self.noise_seed = seed_int(instance_key, experiment, index, "dm-noise")
        self.policy_seed = seed_int(instance_key, experiment, index, "policy") % (2 ** 31 - 1)
        rng = np.random.default_rng(seed_int(instance_key, experiment, index, "instance"))
        d = spec["input_dim"]
        L = spec["n_objectives"]
        N = spec["n_candidates"]
        self.L = L

        direction = rng.normal(size=(N, d))
        direction /= np.linalg.norm(direction, axis=1, keepdims=True)
        radius = self.candidate_radius * rng.uniform(size=N) ** (1.0 / d)
        X = 0.5 + direction * radius[:, None]

        A = rng.normal(size=(d, d))
        Q, R = np.linalg.qr(A)
        Q = Q * np.sign(np.diag(R))[None, :]
        W = rng.normal(size=(WARP_FEATURES, d)) / WARP_LENGTHSCALE
        phase = rng.uniform(0.0, 2.0 * math.pi, size=WARP_FEATURES)
        amp = rng.normal(size=(WARP_FEATURES, d))
        warp = self.warp_amplitude * math.sqrt(2.0 / WARP_FEATURES) * np.cos(X @ W.T + phase) @ amp
        warp = np.clip(warp, -self.warp_clip * self.warp_amplitude, self.warp_clip * self.warp_amplitude)
        Z = np.clip(0.5 + (X - 0.5) @ Q.T + warp, 0.0, 1.0)
        F = RAW_BENCHMARKS[spec["benchmark"]](Z)
        lo = F.min(axis=0)
        hi = F.max(axis=0)
        Y = 1.0 - (F - lo) / np.maximum(hi - lo, 1e-12)
        self.X = X
        self.Y = Y

        # Hidden ideal bounds and preferences (paper A.4.1).
        hard = soft = None
        for _ in range(1000):
            hard = rng.uniform(0.0, 0.45, size=L)
            soft = rng.uniform(hard + 0.5, 1.0)
            if np.mean(np.all(Y > hard, axis=1)) >= 0.02:
                break
        u = np.maximum(rng.normal(soft, np.abs(hard - soft) / 3.0), 0.02)
        lam = u / np.sum(u)
        self.hard_star = hard
        self.soft_star = soft
        self.lam_star = lam
        scal = chebyshev(shf_utility(Y, hard, soft), lam)
        self.ideal = int(np.argmax(scal))
        self.y_star = Y[self.ideal].copy()
        floor = chebyshev_floor(lam)
        best = scal[self.ideal]
        ratio = (scal - floor) / max(best - floor, 1e-12)
        self.ratio = np.clip(np.where(np.isfinite(ratio), ratio, 0.0), 0.0, 1.0)
        # DM's own (noise-free) utility, with infeasible points ordered by violation.
        violation = np.sum(np.maximum(hard - Y, 0.0), axis=1)
        self.dm_value = np.where(np.isfinite(scal), scal, floor - 1.0 - violation)

        self.hard0, self.soft0 = self.initial_bounds(rng, Y, hard, soft)
        self.step_scale = float(rng.uniform(0.7, 1.3))
        self.initial = [int(i) for i in rng.choice(N, size=BUDGET["initial_points"], replace=False)]

    def initial_bounds(self, rng, Y, hard, soft):
        """The decision-maker's initial stated bounds: an imprecise prior whose
        hard bound is over-optimistic (excludes the ideal point) in one objective."""
        L = len(hard)
        over = int(rng.integers(L))
        h0 = None
        for attempt in range(1000):
            h0 = hard + rng.uniform(-0.1, 0.2, size=L)
            if self.aspiration is not None:
                h0[over] = self.y_star[over] + (0.97 ** attempt) * rng.uniform(*self.aspiration)
            h0 = np.clip(h0, 0.0, 0.9)
            if np.mean(np.all(Y > h0, axis=1)) >= 0.01:
                break
        s0 = np.clip(soft + rng.normal(0.0, 0.1, size=L), h0 + 0.1, 1.0)
        return h0, s0

    def public_start(self, episode: int) -> dict:
        return {
            "type": "episode",
            "experiment": self.experiment,
            "episode": episode,
            "n_objectives": self.L,
            "input_dim": int(self.X.shape[1]),
            "candidates": np.round(self.X, 6).tolist(),
            "initial": {
                "indices": list(self.initial),
                "values": np.round(self.Y[self.initial], 9).tolist(),
            },
            "stated_bounds": {
                "hard": np.round(self.hard0, 9).tolist(),
                "soft": np.round(self.soft0, 9).tolist(),
            },
            "budget": dict(BUDGET),
            "feedback_costs": dict(FEEDBACK_COSTS),
            "utility_model": {
                "shf_beta": SHF_BETA,
                "shf_zeta": SHF_ZETA,
                "chebyshev_gamma": CHEB_GAMMA,
                "ideal_utility": Z_STAR,
            },
            "rng_seed": int(self.policy_seed),
        }


# ---------------------------------------------------------------------------
# Episodes
# ---------------------------------------------------------------------------

def _index_list(value: object, n: int, name: str) -> list[int]:
    if not isinstance(value, list):
        raise ProtocolError(f"'{name}' must be a list of candidate indices")
    out: list[int] = []
    for item in value:
        if isinstance(item, bool) or not isinstance(item, int):
            raise ProtocolError(f"'{name}' contains a non-integer index: {item!r}")
        if item < 0 or item >= n:
            raise ProtocolError(f"'{name}' index {item} outside [0, {n})")
        out.append(int(item))
    if len(set(out)) != len(out):
        raise ProtocolError(f"'{name}' contains duplicate indices")
    return out


class Episode:
    """Server side of one interaction episode."""

    def __init__(self, inst: Instance):
        self.inst = inst
        self.n = len(inst.Y)
        self.evaluated: set[int] = set(inst.initial)
        self.units = 0
        self.n_queries = 0
        self.events: list[tuple[int, list[int]]] = []
        self.shown: set[int] = set()
        self.hard = inst.hard0.copy()
        self.soft = inst.soft0.copy()
        self.finished = False

    # -- budget helpers -----------------------------------------------------
    def _evaluate(self, idx: list[int]) -> None:
        new = [i for i in idx if i not in self.evaluated]
        if len(self.evaluated) + len(new) > BUDGET["evaluations"]:
            raise ProtocolError(
                f"objective-evaluation budget exceeded ({len(self.evaluated)} used, "
                f"{len(new)} requested, budget {BUDGET['evaluations']})"
            )
        self.evaluated.update(new)

    def _status(self) -> dict:
        return {
            "units_used": self.units,
            "units_left": BUDGET["interaction_units"] - self.units,
            "evaluations_used": len(self.evaluated),
            "evaluations_left": BUDGET["evaluations"] - len(self.evaluated),
        }

    # -- protocol -------------------------------------------------------------
    def handle(self, msg: object) -> dict | None:
        if self.finished:
            raise ProtocolError("message received after finish")
        if not isinstance(msg, dict):
            raise ProtocolError("each message must be a JSON object")
        kind = msg.get("type")
        if kind == "evaluate":
            idx = _index_list(msg.get("indices"), self.n, "indices")
            self._evaluate(idx)
            out = {"type": "values", "indices": idx,
                   "values": np.round(self.inst.Y[idx], 9).tolist()}
            out.update(self._status())
            return out
        if kind == "query":
            return self._query(msg)
        if kind == "finish":
            self.finished = True
            return None
        raise ProtocolError(f"unknown message type {kind!r}")

    def _query(self, msg: dict) -> dict:
        feedback = msg.get("feedback")
        points = _index_list(msg.get("points"), self.n, "points")
        sensitivity = _index_list(msg.get("sensitivity", []), self.n, "sensitivity")
        if feedback == "bounds":
            if not 1 <= len(points) <= BUDGET["max_query_points"]:
                raise ProtocolError("bounds query needs 1..max_query_points points")
            if len(sensitivity) > BUDGET["max_sensitivity_points"]:
                raise ProtocolError("too many sensitivity points")
            if set(points) & set(sensitivity):
                raise ProtocolError("sensitivity points must differ from query points")
            cost = FEEDBACK_COSTS["bounds"]
        elif feedback == "pairwise":
            if len(points) != 2 or sensitivity:
                raise ProtocolError("pairwise query needs exactly 2 points and no sensitivity points")
            cost = FEEDBACK_COSTS["pairwise"]
        elif feedback == "ranking":
            if not 2 <= len(points) <= BUDGET["max_ranking_points"] or sensitivity:
                raise ProtocolError("ranking query needs 2..max_ranking_points points")
            cost = len(points)
        else:
            raise ProtocolError(f"unknown feedback type {feedback!r}")
        if self.units + cost > BUDGET["interaction_units"]:
            raise ProtocolError("interaction-unit budget exceeded")
        displayed = points + sensitivity
        self._evaluate(displayed)
        rng = np.random.default_rng([self.inst.noise_seed, self.n_queries])
        if feedback == "bounds":
            response = self._bounds_feedback(points, sensitivity, rng)
        elif feedback == "pairwise":
            response = self._preference_feedback(points, rng, "pairwise")
        else:
            response = self._preference_feedback(points, rng, "ranking")
        self.units += cost
        self.n_queries += 1
        self.events.append((self.units, displayed))
        self.shown.update(displayed)
        response["displayed"] = displayed
        response["values"] = np.round(self.inst.Y[displayed], 9).tolist()
        response.update(self._status())
        return response

    def _preference_feedback(self, points: list[int], rng: np.random.Generator, kind: str) -> dict:
        noisy = self.inst.dm_value[points] + rng.normal(0.0, DM_PREF_NOISE, size=len(points))
        order = [points[i] for i in np.argsort(-noisy, kind="stable")]
        if kind == "pairwise":
            return {"type": "pairwise_feedback", "preferred": order[0], "other": order[1]}
        return {"type": "ranking_feedback", "ranking": order}

    def _bounds_feedback(self, points: list[int], sensitivity: list[int], rng: np.random.Generator) -> dict:
        inst = self.inst
        y_star = inst.y_star
        displayed = points + sensitivity
        Y_obs = inst.Y[displayed] + rng.normal(0.0, DM_OBS_NOISE, size=(len(displayed), inst.L))
        dist = np.linalg.norm(Y_obs - y_star, axis=1)
        violation = self.hard - y_star
        if np.max(violation) > 0.0:
            mode = "relax"
            dim = int(np.argmax(violation))
            ref = int(np.argmin(dist))
        else:
            mode = "tighten"
            dim = int(np.argmax(y_star - self.hard))
            ref = int(np.argmax(dist))
        deviation = abs(Y_obs[ref, dim] - y_star[dim])
        weight = float(np.clip(rng.normal(deviation, DM_STEP_NOISE), 0.02, 1.0)) * inst.step_scale
        boost = 1.0
        if mode == "relax" and sensitivity:
            best_prev = max((inst.Y[i, dim] for i in self.shown), default=-np.inf)
            if any(inst.Y[i, dim] > best_prev for i in sensitivity):
                boost = DM_TMOSH_BOOST
        previous_hard = self.hard.copy()
        previous_soft = self.soft.copy()
        if mode == "tighten" and self.soft[dim] - self.hard[dim] < DM_SOFT_SWITCH:
            bound = "soft"
            direction = 1.0 if y_star[dim] >= self.soft[dim] else -1.0
            step = DM_SOFT_STEP * weight
            self.soft[dim] = float(np.clip(self.soft[dim] + direction * step,
                                           self.hard[dim] + DM_MIN_GAP, 1.0))
            old, new = previous_soft[dim], self.soft[dim]
        else:
            bound = "hard"
            step = DM_HARD_STEP * weight * boost
            if mode == "relax":
                self.hard[dim] = float(np.clip(self.hard[dim] - step, 0.0, self.soft[dim] - DM_MIN_GAP))
            else:
                self.hard[dim] = float(np.clip(self.hard[dim] + step, 0.0, self.soft[dim] - DM_MIN_GAP))
            old, new = previous_hard[dim], self.hard[dim]
        return {
            "type": "bounds_feedback",
            "objective": dim,
            "bound": bound,
            "previous": round(float(old), 9),
            "value": round(float(new), 9),
            "stated_bounds": {
                "hard": np.round(self.hard, 9).tolist(),
                "soft": np.round(self.soft, 9).tolist(),
            },
        }

    # -- scoring --------------------------------------------------------------
    def curve(self) -> list[float]:
        """SHF utility ratio after each interaction unit 1..budget."""
        total = BUDGET["interaction_units"]
        out = []
        for unit in range(1, total + 1):
            best = 0.0
            for done_at, idx in self.events:
                if done_at <= unit and idx:
                    best = max(best, float(np.max(self.inst.ratio[idx])))
            out.append(best)
        return out

    def summary(self) -> dict:
        curve = self.curve()
        for value in curve:
            if not (0.0 <= value <= 1.0) or not math.isfinite(value):
                raise ProtocolError("internal error: ratio outside [0, 1]")
        return {
            "final_ratio": curve[-1],
            "auc_ratio": float(np.mean(curve)),
            "curve": curve,
            "units_used": self.units,
            "evaluations_used": len(self.evaluated),
            "points_shown": len(self.shown),
            "queries": self.n_queries,
        }
