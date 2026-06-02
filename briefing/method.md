# Paper's Method

## Key Contribution

The paper proposes Active-MoSH, an interactive multi-objective preference learning framework that combines soft and hard bound feedback, probabilistic preference inference, active Pareto subset sampling, and a trust-building sensitivity-analysis component called T-MoSH.

## Approach

Objectives are mapped through soft-hard utility functions parameterized by decision-maker soft and hard bounds. The system maintains posterior beliefs over preference weights and bounds. At each interaction, it uses random scalarizations sampled from these posteriors with GP-UCB objective models to generate a dense set of candidate Pareto points, then sparsifies them into a small query set. When the decision-maker adjusts a bound, the method interprets that adjustment as an implicit ranking of query points and updates the preference posterior with a Plackett-Luce likelihood via Metropolis-Hastings. T-MoSH searches for adjacent candidates with positive expected improvement under slight bound perturbations to increase confidence that better regions have not been missed.

## Main Claims

The primary claim is that soft-hard bound feedback with probabilistic active sampling reaches high-utility preferred tradeoffs more efficiently than standard pairwise, ranking, partial-ranking, or random feedback mechanisms. Secondary claims are that T-MoSH improves trust and that the preference-modeling and active-query components are important in ablation studies.
