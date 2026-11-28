"""Counts who the live digests suggested: location group, visibility tier, career path and how they were found.
Reads every digests/*.md (except failed runs), so it also covers digests written before run summaries kept these
fields. Names are not written out.

    python tools/digest_stats.py        -> eval/results/live_digests.json
"""
import collections
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent


def people(md):
    """One dict per candidate from the details blocks ("### N. Name: role" ... bullet lines)."""
    out = []
    for block in re.split(r"^### \d+\. ", md, flags=re.M)[1:]:
        field = lambda label: (re.search(rf"^- \*\*{label}:\*\* (.+)$", block, re.M) or [None, ""])[1]
        loc = field("Location")
        found = field("Found via")
        out.append({
            "location_group": loc.split(":", 1)[0].strip() if loc else "unknown",
            "tier": field("Visibility").split(" ", 1)[0] or "unknown",
            "career_path": field("Career path").split(" (", 1)[0] or "unknown",
            "found_via": "directory" if found.startswith("directory") else
                         "nomination" if found.startswith("nominated") else "web search" if found else "unknown",
            "journey_searched": (re.search(r"web search \((.*?)\): \"", found) or [None, ""])[1].split("; field:")[0],
        })
    # sector is shown only in the "At a glance" lines (digests from Nov 28 on): "Group: place · sector · tier · path"
    sectors = re.findall(r"^\s+[^\n:]+:[^·\n]*·\s*(\w+)\s*·\s*[\w-]+\s*·", md, re.M)
    if out and len(sectors) == len(out):
        for person, sector in zip(out, sectors):
            person["sector"] = sector
    if not out:  # short recovered records keep only the glance list: "N. **Name**: role" then "Group: place · sector · tier · path"
        for m in re.finditer(r"^\d+\. \*\*[^*]+\*\*:.*\n(?:\s+\*.*\*\s*\n)?\s+([^:\n]+):[^·\n]*·\s*(\w+)\s*·\s*([\w-]+)\s*·\s*(.+)$", md, re.M):
            out.append({"location_group": m[1].strip(), "sector": m[2], "tier": m[3], "career_path": m[4].strip(),
                        "found_via": "unknown", "journey_searched": ""})
    return out


def main():
    rows = []
    for path in sorted((ROOT / "digests").glob("*.md")):
        if "failed" in path.name:
            continue
        for p in people(path.read_text()):
            rows.append({**p, "digest": path.name})
    count = lambda k: dict(collections.Counter(r.get(k) or "unknown" for r in rows).most_common())
    res = {"digests": sorted({r["digest"] for r in rows}), "candidates": len(rows),
           "location_group": count("location_group"), "tier": count("tier"), "career_path": count("career_path"),
           "found_via": count("found_via"), "sector": count("sector"),
           "journeys_searched": dict(collections.Counter(r["journey_searched"] for r in rows
                                                         if r["journey_searched"]).most_common())}
    (ROOT / "eval" / "results" / "live_digests.json").write_text(json.dumps(res, indent=2) + "\n")
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
