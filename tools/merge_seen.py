"""Merge two copies of data/seen.json (e.g. the copy on main and the copy a GitHub Actions run just wrote).
URLs and names: the union of both. Directories: the later harvest date of the two.

    python tools/merge_seen.py <theirs.json> <mine.json>  > data/seen.json
"""
import json
import sys


def merge(t, m):
    out = {"urls": sorted(set(t.get("urls", [])) | set(m.get("urls", []))),
           "names": sorted(set(t.get("names", [])) | set(m.get("names", []))),
           "directories": dict(t.get("directories", {}))}
    for url, day in m.get("directories", {}).items():
        out["directories"][url] = max(day, out["directories"].get(url, ""))
    for k in set(t) | set(m):  # keep any other keys, preferring mine
        if k not in out:
            out[k] = m.get(k, t.get(k))
    return out


if __name__ == "__main__":
    t, m = (json.load(open(p)) for p in sys.argv[1:3])
    print(json.dumps(merge(t, m), indent=2, sort_keys=True))
