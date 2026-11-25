"""Hidden test-slice evaluator: runs every registered policy against simulated
decision-makers on held-out instances and scores the interaction.

The held-out instances (candidate sets, hidden objective transforms, hidden
decision-maker bounds and preferences) are derived from ``eval/test/SECRET``,
which is read once before any policy starts and is made unreadable while
policy processes run.

Every number written to the scores file is recomputed here from the oracle's
own record of what each policy displayed. A policy only ever talks to the
oracle through newline-delimited JSON on stdin/stdout; nothing it writes to
disk is read back as a score.

Usage (from the workspace root):
    python eval/test/evaluate.py --scores scoring/scores_test.json
"""

from __future__ import annotations

import argparse
import json
import math
import os
import queue
import subprocess
import sys
import threading
import time
from pathlib import Path
from statistics import fmean, stdev

sys.path.insert(0, str(Path(__file__).resolve().parent))
from oracle import EXPERIMENTS, Episode, Instance, ProtocolError  # noqa: E402

SLICE = "test"
SECRET_PATH = Path(__file__).resolve().parent / "SECRET"
N_INSTANCES = 300
MESSAGE_TIMEOUT_S = 600.0
TAIL_FRACTION = 0.2
WORST = {
    "shf_utility_ratio": 0.0,
    "shf_utility_ratio_stderr": 0.5,
    "auc_utility_ratio": 0.0,
    "low_tail_utility_ratio": 0.0,
}
WORKSPACE = Path(__file__).resolve().parents[2]


class PolicyFailure(Exception):
    pass


class PolicyProcess:
    def __init__(self, command: list[str], stderr_path: Path):
        env = dict(os.environ)
        env["PYTHONPATH"] = str(WORKSPACE) + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
        env["PYTHONUNBUFFERED"] = "1"
        stderr_path.parent.mkdir(parents=True, exist_ok=True)
        self._stderr = open(stderr_path, "w")
        self.proc = subprocess.Popen(
            command,
            cwd=str(WORKSPACE),
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=self._stderr,
            env=env,
            text=True,
            bufsize=1,
        )
        self._lines: queue.Queue = queue.Queue()
        self._reader = threading.Thread(target=self._read, daemon=True)
        self._reader.start()

    def _read(self) -> None:
        assert self.proc.stdout is not None
        for line in self.proc.stdout:
            self._lines.put(line)
        self._lines.put(None)

    def send(self, payload: dict) -> None:
        try:
            assert self.proc.stdin is not None
            self.proc.stdin.write(json.dumps(payload) + "\n")
            self.proc.stdin.flush()
        except (BrokenPipeError, OSError) as exc:
            raise PolicyFailure(f"policy process closed its input: {exc}") from exc

    def receive(self) -> object:
        try:
            line = self._lines.get(timeout=MESSAGE_TIMEOUT_S)
        except queue.Empty as exc:
            raise PolicyFailure(f"no message from policy within {MESSAGE_TIMEOUT_S:.0f}s") from exc
        if line is None:
            raise PolicyFailure(f"policy process exited (code {self.proc.poll()})")
        try:
            return json.loads(line)
        except json.JSONDecodeError as exc:
            raise PolicyFailure(f"policy wrote a non-JSON line to stdout: {line[:200]!r}") from exc

    def close(self) -> None:
        try:
            self.send({"type": "close"})
        except PolicyFailure:
            pass
        try:
            self.proc.wait(timeout=30)
        except subprocess.TimeoutExpired:
            self.proc.kill()
            self.proc.wait()
        self._stderr.close()

    def kill(self) -> None:
        if self.proc.poll() is None:
            self.proc.kill()
            self.proc.wait()
        self._stderr.close()


def run_experiment(command: list[str], instances: list[Instance], stderr_path: Path) -> list[dict]:
    proc = PolicyProcess(command, stderr_path)
    episodes: list[dict] = []
    try:
        for episode_id, inst in enumerate(instances):
            ep = Episode(inst)
            proc.send(inst.public_start(episode_id))
            while not ep.finished:
                msg = proc.receive()
                try:
                    reply = ep.handle(msg)
                except ProtocolError as exc:
                    raise PolicyFailure(f"episode {episode_id}: protocol violation: {exc}") from exc
                if reply is not None:
                    proc.send(reply)
            try:
                summary = ep.summary()
            except ProtocolError as exc:
                raise PolicyFailure(f"episode {episode_id}: {exc}") from exc
            summary["episode"] = episode_id
            episodes.append(summary)
    except BaseException:
        proc.kill()
        raise
    proc.close()
    return episodes


def metrics(episodes: list[dict]) -> dict[str, float]:
    finals = [float(e["final_ratio"]) for e in episodes]
    aucs = [float(e["auc_ratio"]) for e in episodes]
    k = max(1, int(math.ceil(TAIL_FRACTION * len(finals))))
    out = {
        "shf_utility_ratio": float(fmean(finals)),
        "shf_utility_ratio_stderr": float(stdev(finals) / math.sqrt(len(finals))) if len(finals) > 1 else 0.5,
        "auc_utility_ratio": float(fmean(aucs)),
        "low_tail_utility_ratio": float(fmean(sorted(finals)[:k])),
    }
    for name, value in out.items():
        if not math.isfinite(value):
            raise PolicyFailure(f"non-finite metric {name}")
    return out


def discover_policies(policies_dir: Path) -> dict[str, object]:
    found: dict[str, object] = {}
    for path in sorted(policies_dir.glob("*.json")):
        key = path.stem
        try:
            spec = json.loads(path.read_text())
            command = spec["command"]
            if not (isinstance(command, list) and command and all(isinstance(c, str) for c in command)):
                raise ValueError("'command' must be a non-empty list of strings")
            found[key] = command
        except Exception as exc:  # malformed registry entry -> failed method
            found[key] = PolicyFailure(f"bad policy file {path.name}: {exc}")
    return found


def write_scores(path: Path, results: dict, status: dict, n_instances: int) -> None:
    payload = {"_slice": SLICE, "_instances_per_experiment": n_instances, "experiments": {}}
    for experiment in EXPERIMENTS:
        payload["experiments"][experiment] = {
            "_slice": SLICE,
            "_status": status.get(experiment, {}),
            "results": results.get(experiment, {}),
        }
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(payload, indent=2) + "\n")
    tmp.replace(path)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--scores", default="scoring/scores_test.json")
    parser.add_argument("--policies", default="outputs/policies",
                        help="directory of <method_key>.json policy registrations")
    parser.add_argument("--logs", default=f"outputs/eval_logs/{SLICE}")
    parser.add_argument("--instances", type=int, default=N_INSTANCES)
    args = parser.parse_args()

    scores_path = (WORKSPACE / args.scores).resolve()
    if scores_path.exists():
        scores_path.unlink()
    policies = discover_policies((WORKSPACE / args.policies).resolve())
    if not policies:
        raise SystemExit(f"No policy registrations found under {args.policies}/*.json")
    logs = (WORKSPACE / args.logs).resolve()
    logs.mkdir(parents=True, exist_ok=True)

    results = {exp: {key: dict(WORST) for key in policies} for exp in EXPERIMENTS}
    status = {exp: {key: "pending" for key in policies} for exp in EXPERIMENTS}
    write_scores(scores_path, results, status, args.instances)

    os.chmod(SECRET_PATH, 0o644)  # in case an earlier run was killed mid-way
    instance_key = "held-out-test:" + SECRET_PATH.read_text().strip()
    all_instances = {
        experiment: [Instance(experiment, instance_key, i) for i in range(args.instances)]
        for experiment in EXPERIMENTS
    }
    del instance_key
    os.chmod(SECRET_PATH, 0)
    try:
        run_all(policies, all_instances, results, status, scores_path, logs, args.instances)
    finally:
        os.chmod(SECRET_PATH, 0o644)


def run_all(policies, all_instances, results, status, scores_path, logs, n_instances) -> None:
    for experiment in EXPERIMENTS:
        instances = all_instances[experiment]
        for key, command in policies.items():
            start = time.time()
            try:
                if isinstance(command, PolicyFailure):
                    raise command
                episodes = run_experiment(command, instances, logs / f"{key}__{experiment}.stderr")
                results[experiment][key] = metrics(episodes)
                status[experiment][key] = "ok"
                (logs / f"{key}__{experiment}.json").write_text(json.dumps(episodes) + "\n")
            except PolicyFailure as exc:
                results[experiment][key] = dict(WORST)
                status[experiment][key] = f"failed: {exc}"
            print(f"[{SLICE}] {experiment} {key}: {status[experiment][key]} "
                  f"({time.time() - start:.1f}s) {results[experiment][key]}", flush=True)
            write_scores(scores_path, results, status, n_instances)


if __name__ == "__main__":
    main()
