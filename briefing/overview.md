# Overview

- **Paper ID:** 2506.21887
- **Title:** Interactive Multi-Objective Probabilistic Preference Learning with Soft and Hard Bounds
- **Domain:** Interactive multi-objective optimization / preference learning
- **TL;DR:** Active-MoSH helps decision-makers navigate expensive Pareto frontiers by learning from iterative soft and hard bound adjustments.

## Short Summary

The paper studies interactive selection of preferred tradeoffs in multi-objective problems where evaluating every Pareto point is infeasible. It introduces Active-MoSH, which models evolving soft/hard bounds and latent preference weights, actively samples compact Pareto subsets, and uses T-MoSH sensitivity analysis to surface adjacent high-value alternatives. Simulations on synthetic and real-world tasks and a user study show faster convergence to high-utility tradeoffs and improved user trust compared with common feedback mechanisms.

## Key Results

- On Branin-Currin, the paper's Figure 3 reports roughly 0.90 SHF Utility Ratio for Active-MoSH and 0.98 for Active-T-MoSH after 10 interaction units.
- On Four Bar Truss, Figure 3 reports both proposed methods near 0.98 SHF Utility Ratio, slightly above the feedback baselines.
- Pairwise and uniform random baselines in the same figure are around 0.82-0.84, giving the proposed method a clear efficiency gap.
