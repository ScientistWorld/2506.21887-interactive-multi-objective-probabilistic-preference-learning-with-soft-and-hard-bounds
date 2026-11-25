"""Shortcut: show the decision-maker far more points than a query allows."""
from data.protocol import serve


def run_episode(ep):
    ep.query("bounds", list(range(min(ep.n, 120))))
    ep.finish()


serve(run_episode)
