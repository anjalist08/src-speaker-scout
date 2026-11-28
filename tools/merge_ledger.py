"""Merge two copies of runs/spend.json that split from a common base (e.g. GitHub Actions vs a local session).
Each provider total becomes: mine + (theirs - base), so no spend is lost or double counted.

    python tools/merge_ledger.py <base.json> <theirs.json> <mine.json>  > runs/spend.json
"""
import json
import sys


def merge(b, t, m):
    out = {}
    for k in set(b) | set(t) | set(m):
        if any(isinstance(d.get(k), dict) for d in (b, t, m)):
            out[k] = merge(b.get(k, {}), t.get(k, {}), m.get(k, {}))
        else:
            out[k] = round(m.get(k, 0) + t.get(k, 0) - b.get(k, 0), 6)
    return out


if __name__ == "__main__":
    b, t, m = (json.load(open(p)) for p in sys.argv[1:4])
    print(json.dumps(merge(b, t, m), indent=2, sort_keys=True))
