"""Method-agnostic benchmark definitions for multi-objective preference learning."""

from __future__ import annotations

import numpy as np


def make_grid(n_per_dim: int = 35, dims: int = 2) -> np.ndarray:
    axis = np.linspace(0.0, 1.0, n_per_dim)
    meshes = np.meshgrid(*([axis] * dims))
    return np.column_stack([m.ravel() for m in meshes])


def branin_currin(X: np.ndarray) -> np.ndarray:
    """Normalized Branin-Currin objectives on [0, 1]^2, both maximized.

    Branin is naturally minimized, so it is inverted after normalization.
    Currin is naturally maximized. Normalization is over the supplied candidate
    set, which is fixed by the benchmark configuration.
    """
    x1 = X[:, 0]
    x2 = X[:, 1]

    x1_b = 15.0 * x1 - 5.0
    x2_b = 15.0 * x2
    a = 1.0
    b = 5.1 / (4.0 * np.pi**2)
    c = 5.0 / np.pi
    r = 6.0
    s = 10.0
    t = 1.0 / (8.0 * np.pi)
    branin = a * (x2_b - b * x1_b**2 + c * x1_b - r) ** 2 + s * (1.0 - t) * np.cos(x1_b) + s

    x2_safe = np.clip(x2, 1e-6, 1.0)
    factor = 1.0 - np.exp(-1.0 / (2.0 * x2_safe))
    numerator = 2300.0 * x1**3 + 1900.0 * x1**2 + 2092.0 * x1 + 60.0
    denominator = 100.0 * x1**3 + 500.0 * x1**2 + 4.0 * x1 + 20.0
    currin = factor * numerator / denominator

    branin_max = 1.0 - _normalize(branin)
    currin_max = _normalize(currin)
    return np.column_stack([branin_max, currin_max])


def dtlz2(X: np.ndarray, objectives: int = 3) -> np.ndarray:
    """Normalized DTLZ2 objectives, converted to a maximization benchmark.

    The paper uses the BoTorch DTLZ2 synthetic problem as a three-objective
    tradeoff surface. This finite-grid variant preserves the same analytic
    objective geometry while scaling continuous optimization to reusable
    candidate selection.
    """
    if objectives != 3:
        raise ValueError("This reproduction currently supports three-objective DTLZ2.")
    if X.shape[1] < objectives:
        raise ValueError("DTLZ2 requires at least as many input dimensions as objectives.")

    g = np.sum((X[:, objectives - 1:] - 0.5) ** 2, axis=1)
    f1 = (1.0 + g) * np.cos(0.5 * np.pi * X[:, 0]) * np.cos(0.5 * np.pi * X[:, 1])
    f2 = (1.0 + g) * np.cos(0.5 * np.pi * X[:, 0]) * np.sin(0.5 * np.pi * X[:, 1])
    f3 = (1.0 + g) * np.sin(0.5 * np.pi * X[:, 0])
    Y = np.column_stack([f1, f2, f3])
    return np.column_stack([_normalize(Y[:, j]) for j in range(Y.shape[1])])


def four_bar_truss(X_unit: np.ndarray) -> np.ndarray:
    """Normalized RE-21 four-bar truss objectives, both converted to maximize.

    The original engineering benchmark minimizes structural volume and joint
    displacement over four design variables. Active-MoSH assumes maximization,
    so both objectives are normalized on the supplied candidate set and
    inverted.
    """
    force = 10.0
    elastic_modulus = 2.0e5
    length = 200.0
    stress = 10.0
    a = force / stress
    lows = np.array([a, np.sqrt(2.0) * a, np.sqrt(2.0) * a, a])
    highs = np.array([3.0 * a, 3.0 * a, 3.0 * a, 3.0 * a])
    X = lows + X_unit * (highs - lows)
    x1, x2, x3, x4 = X.T

    volume = length * (2.0 * x1 + np.sqrt(2.0) * x2 + np.sqrt(x3) + x4)
    displacement = (force * length / elastic_modulus) * (
        2.0 / x1 + 2.0 * np.sqrt(2.0) / x2 - 2.0 * np.sqrt(2.0) / x3 + 2.0 / x4
    )
    return np.column_stack([1.0 - _normalize(volume), 1.0 - _normalize(displacement)])


def _normalize(values: np.ndarray) -> np.ndarray:
    low = np.min(values)
    high = np.max(values)
    return (values - low) / max(high - low, 1e-12)
