# Train/Test Evaluation Design Notes (hardened, iteration 11)

- The simulated decision-maker, benchmark instances, budgets and scoring live in `eval/train/oracle.py`
  and an independent copy `eval/test/oracle.py`; `eval/train/evaluate.py` and `eval/test/evaluate.py` drive
  registered policies (`outputs/policies/<key>.json`) over a JSON-lines protocol and recompute every metric
  from what each policy displayed. Neither slice imports the other, `method/` or `data/`.
- Train: 100 public decision-makers per experiment (public instance key). Hidden test: 300 per experiment,
  derived from `eval/test/SECRET`, which is unreadable while policies run. Every policy sees the same
  instances (paired comparisons).
- Budgets (10 interaction units, 5+1 displayed points per bounds query, 128 evaluations) are enforced by the
  oracle; any violation, crash or hang gives the experiment worst values. Score files are deleted and
  pre-filled with worst values before any policy runs.
- See `HARDENING.md` for the checks (variants, shortcut probes, paired bootstrap) and
  `redteam/hardening/` to rerun them.
