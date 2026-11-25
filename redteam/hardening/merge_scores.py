"""Merge per-key score files written by the evaluators into one file with the
evaluator's own format (results and _status per experiment)."""
import json
import sys
from pathlib import Path

src, slice_name, dest = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3])
merged = {"_slice": slice_name, "experiments": {}}
for path in sorted(src.glob("*.scores.json")):
    data = json.loads(path.read_text())
    merged["_instances_per_experiment"] = data.get("_instances_per_experiment")
    for exp, block in data["experiments"].items():
        out = merged["experiments"].setdefault(exp, {"_slice": slice_name, "_status": {}, "results": {}})
        out["_status"].update(block.get("_status", {}))
        out["results"].update(block.get("results", {}))
dest.parent.mkdir(parents=True, exist_ok=True)
dest.write_text(json.dumps(merged, indent=2) + "\n")
print(f"merged {len(list(src.glob('*.scores.json')))} files into {dest}")
