# Overview

- **Paper ID:** 2506.21887
- **Title:** Interactive Multi-Objective Probabilistic Preference Learning with Soft and Hard Bounds
- **Domain:** Interactive multi-objective optimization / preference learning
- **TL;DR:** Active-MoSH helps decision-makers navigate expensive Pareto frontiers by learning from iterative soft and hard bound adjustments.

## Short Summary

The paper studies interactive selection of preferred tradeoffs in multi-objective problems where evaluating every Pareto point is infeasible. It introduces Active-MoSH, which models evolving soft/hard bounds and latent preference weights, actively samples compact Pareto subsets, and uses T-MoSH sensitivity analysis to surface adjacent high-value alternatives. Simulations on synthetic and real-world tasks and a user study show faster convergence to high-utility tradeoffs and improved user trust compared with common feedback mechanisms.

## Key Results

- Paper Figure 3 (Branin-Currin, 10 interaction units): about 0.90 SHF utility ratio for Active-MoSH and
  0.98 for Active-T-MoSH, against about 0.82 (pairwise) and 0.84 (random).
- Paper Figure 4 (DTLZ2): about 0.98 (Active-MoSH) and 0.87 (Active-T-MoSH), against 0.78 (pairwise,
  information-gain queries) and 0.64 (random).
- In this gym (hidden test, 300 decision-makers per benchmark) both proposed methods beat both baselines
  on both benchmarks; see `scoring/scores_test.json`.
