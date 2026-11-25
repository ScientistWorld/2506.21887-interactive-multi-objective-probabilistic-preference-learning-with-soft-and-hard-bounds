"""Client side of the interaction protocol (method-agnostic helper).

The evaluator starts a policy as a subprocess and exchanges newline-delimited
JSON messages on stdin/stdout. A policy only needs to implement a function
``run_episode(episode)`` and call ``serve(run_episode)``::

    from data.protocol import serve

    def run_episode(ep):
        ep.evaluate([3, 17])                       # objective values, counted
        reply = ep.query("bounds", points=[3, 17])  # 2 interaction units
        ep.finish()

    serve(run_episode)

Anything printed to stdout by the policy would corrupt the protocol, so
``serve`` redirects ``sys.stdout`` to stderr; log to stderr.
"""

from __future__ import annotations

import json
import sys
from typing import Callable, Iterable

import numpy as np

_PROTOCOL_OUT = sys.stdout
_PROTOCOL_IN = sys.stdin


def _send(payload: dict) -> None:
    _PROTOCOL_OUT.write(json.dumps(payload) + "\n")
    _PROTOCOL_OUT.flush()


def _receive() -> dict:
    line = _PROTOCOL_IN.readline()
    if not line:
        raise EOFError("evaluator closed the connection")
    return json.loads(line)


class EpisodeClient:
    """Everything a policy can see and do during one episode."""

    def __init__(self, start: dict):
        self.start = start
        self.experiment: str = start["experiment"]
        self.episode: int = start["episode"]
        self.L: int = start["n_objectives"]
        self.X = np.asarray(start["candidates"], dtype=float)
        self.n = len(self.X)
        self.budget: dict = start["budget"]
        self.costs: dict = start["feedback_costs"]
        self.utility_model: dict = start["utility_model"]
        self.rng_seed: int = start["rng_seed"]
        self.hard = np.asarray(start["stated_bounds"]["hard"], dtype=float)
        self.soft = np.asarray(start["stated_bounds"]["soft"], dtype=float)
        self.initial_hard = self.hard.copy()
        self.initial_soft = self.soft.copy()
        self.values: dict[int, np.ndarray] = {}
        for idx, val in zip(start["initial"]["indices"], start["initial"]["values"]):
            self.values[int(idx)] = np.asarray(val, dtype=float)
        self.units_left: int = int(self.budget["interaction_units"])
        self.evaluations_left: int = int(self.budget["evaluations"]) - len(self.values)
        self.displayed: list[int] = []
        self.finished = False

    # -- helpers -------------------------------------------------------------
    @property
    def evaluated(self) -> list[int]:
        return list(self.values.keys())

    def Y(self, indices: Iterable[int]) -> np.ndarray:
        return np.asarray([self.values[int(i)] for i in indices], dtype=float).reshape(-1, self.L)

    def _update_status(self, reply: dict) -> None:
        self.units_left = int(reply.get("units_left", self.units_left))
        self.evaluations_left = int(reply.get("evaluations_left", self.evaluations_left))

    # -- protocol actions --------------------------------------------------------
    def evaluate(self, indices: Iterable[int]) -> np.ndarray:
        idx = [int(i) for i in indices]
        new = [i for i in dict.fromkeys(idx) if i not in self.values]
        if new:
            _send({"type": "evaluate", "indices": new})
            reply = _receive()
            if reply.get("type") != "values":
                raise RuntimeError(f"unexpected reply: {reply}")
            for i, val in zip(reply["indices"], reply["values"]):
                self.values[int(i)] = np.asarray(val, dtype=float)
            self._update_status(reply)
        return self.Y(idx)

    def query(self, feedback: str, points: Iterable[int], sensitivity: Iterable[int] = ()) -> dict:
        payload = {
            "type": "query",
            "feedback": feedback,
            "points": [int(i) for i in points],
            "sensitivity": [int(i) for i in sensitivity],
        }
        _send(payload)
        reply = _receive()
        for i, val in zip(reply.get("displayed", []), reply.get("values", [])):
            self.values[int(i)] = np.asarray(val, dtype=float)
        self.displayed.extend(int(i) for i in reply.get("displayed", []))
        self._update_status(reply)
        if reply.get("type") == "bounds_feedback":
            self.hard = np.asarray(reply["stated_bounds"]["hard"], dtype=float)
            self.soft = np.asarray(reply["stated_bounds"]["soft"], dtype=float)
        return reply

    def finish(self) -> None:
        if not self.finished:
            _send({"type": "finish"})
            self.finished = True


def serve(run_episode: Callable[[EpisodeClient], None]) -> None:
    """Answer episodes from the evaluator until it closes the connection."""
    sys.stdout = sys.stderr
    while True:
        try:
            msg = _receive()
        except EOFError:
            return
        kind = msg.get("type")
        if kind == "close":
            return
        if kind != "episode":
            raise RuntimeError(f"unexpected message from evaluator: {kind!r}")
        ep = EpisodeClient(msg)
        run_episode(ep)
        ep.finish()
