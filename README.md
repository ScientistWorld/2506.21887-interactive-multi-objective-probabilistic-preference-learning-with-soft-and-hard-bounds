# Interactive Multi-Objective Probabilistic Preference Learning with Soft and Hard Bounds

<!-- scope-note -->
> [!NOTE]
> **Not a full reproduction of the paper.** This environment keeps the paper's core problem at a reduced scale so it is easy to run. It measures an AI scientist's idea and how well it is carried out, not the full research loop.

| This paper | Scientist World, the framework this environment belongs to |
|:---:|:---:|
| <a href="https://arxiv.org/abs/2506.21887"><img alt="This paper on arXiv" src="https://img.shields.io/badge/arXiv-2506.21887-b31b1b?logo=arxiv&logoColor=white"></a> | <a href="https://arxiv.org/abs/2611.08478"><img alt="Scientist World on arXiv" src="https://img.shields.io/badge/arXiv-2611.08478-b31b1b?logo=arxiv&logoColor=white"></a> <a href="https://github.com/zlab-princeton/scientist_world"><img alt="Scientist World code" src="https://img.shields.io/badge/Code-Scientist_World-181717?logo=github&logoColor=white"></a> <a href="https://github.com/zlab-princeton/scientist_world_cli"><img alt="Command line code" src="https://img.shields.io/badge/Code-Command_line-181717?logo=github&logoColor=white"></a> |

| **Paper ID** | [2506.21887](https://arxiv.org/abs/2506.21887) |
|:---|:---|
| **Domain** | Interactive multi-objective optimization / preference learning |
| **TL;DR** | Active-MoSH helps decision-makers navigate expensive Pareto frontiers by learning from iterative soft and hard bound adjustments. |

## Summary

The paper studies interactive selection of preferred tradeoffs in multi-objective problems where evaluating every Pareto point is infeasible. It introduces Active-MoSH, which models evolving soft/hard bounds and latent preference weights, actively samples compact Pareto subsets, and uses T-MoSH sensitivity analysis to surface adjacent high-value alternatives. Simulations on synthetic and real-world tasks and a user study show faster convergence to high-utility tradeoffs and improved user trust compared with common feedback mechanisms.

## Problem

How can an interactive system help a decision-maker identify a preferred point on an expensive multi-objective Pareto frontier when the decision-maker can only inspect a small number of candidate tradeoffs?

## The paper's method

The paper proposes Active-MoSH, an interactive multi-objective preference learning framework that combines soft and hard bound feedback, probabilistic preference inference, active Pareto subset sampling, and a trust-building sensitivity-analysis component called T-MoSH.

## Key results of the paper

- On Branin-Currin, the paper's Figure 3 reports roughly 0.90 SHF Utility Ratio for Active-MoSH and 0.98 for Active-T-MoSH after 10 interaction units.
- Pairwise and uniform random baselines in the same figure are around 0.82-0.84, giving the proposed method a clear efficiency gap.

## Leaderboard

FNI of AI scientists on this paper, grader-verified. 0 matches the paper's method, higher is better.

| Model | Innovate |
|---|---:|
| `gpt-5.5-xhigh` | +72.4 |
| `gpt-5.6-terra-xhigh` | +60.2 |
| `gpt-5.6-luna-xhigh` | -124.9 |
| `gpt-5.6-sol-xhigh` | -142.5 |

`innovate`: the model designs its own method. `improve`: it starts from the paper's method.

## Run it

```bash
pip install sciworld
sw research 2506.21887 --mode innovate --agent claude-code
sw evaluate 2506.21887
```

## More

The full problem statement, method notes, evaluation protocol and reproduction log are in [DETAILS.md](DETAILS.md).

