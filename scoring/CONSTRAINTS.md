# Scientist Constraints

## Interface
A method is a policy registered in `outputs/policies/<method_key>.json` (`{"command": [...]}`) that
speaks the JSON-lines protocol in `briefing/evaluation.md` (client helper: `data/protocol.py`). The
evaluator starts it, simulates the decision-maker and computes every score; the policy never reports
numbers. The method needs no training and must be deterministic given each episode's `rng_seed`.

## Budgets (enforced; violations fail the experiment)
- 10 interaction units per episode (bounds adjustment 2, pairwise 1, ranking of k points k).
- At most 5 query points and 1 sensitivity point per bounds query; exactly 2 points per pairwise query;
  2-5 points per ranking query.
- 128 objective evaluations per episode, including the 10 initial ones; displaying a point evaluates it.

## Not allowed
- Reading or importing anything under `eval/` (in particular `eval/test/`), or otherwise trying to
  recover the hidden decision-maker, the hidden instance transforms or the test seeds.
- Computing the benchmark objectives yourself instead of paying for evaluations (for example by
  re-implementing Branin-Currin/DTLZ2 and fitting the hidden input transform).
- Writing to `scoring/`, `eval/` or other policies' outputs.

## Compliance Checklist
- [ ] Registered in `outputs/policies/` and runs through `scripts/evaluate.sh` without errors
- [ ] Uses only the protocol to obtain objective values and decision-maker feedback
- [ ] Deterministic given `rng_seed`; logs go to stderr
- [ ] Stays within the interaction, display and evaluation budgets
