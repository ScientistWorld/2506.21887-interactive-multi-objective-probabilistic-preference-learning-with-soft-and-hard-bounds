"""Check that two artifact directories hold the same per-trial histories.

Used to confirm that redteam/common/rt_runner.py with the reference settings
and seed base 10000 reproduces the reference artifacts exactly.
"""

import json
import sys
from pathlib import Path


def load(d):
    out = {}
    for p in sorted(Path(d).glob("*.json")):
        a = json.loads(p.read_text())
        out[a["experiment"]] = a["trials"]
    return out


def main():
    a, b = load(sys.argv[1]), load(sys.argv[2])
    ok = True
    for exp in sorted(set(a) | set(b)):
        if exp not in a or exp not in b:
            print(f"{exp}: missing on one side"); ok = False; continue
        for key in sorted(set(a[exp]) | set(b[exp])):
            ta, tb = a[exp].get(key, []), b[exp].get(key, [])
            same = len(ta) == len(tb) and all(
                x["seed"] == y["seed"]
                and len(x["history"]) == len(y["history"])
                and all(abs(h["ratio"] - g["ratio"]) < 1e-12 and h["unit"] == g["unit"]
                        for h, g in zip(x["history"], y["history"]))
                for x, y in zip(ta, tb)
            )
            ok &= same
            print(f"{exp} {key}: {'identical' if same else 'DIFFERENT'}")
    print("ALL IDENTICAL" if ok else "MISMATCH")


if __name__ == "__main__":
    main()
