"""Scores how well a candidate complements the current lineup. Plain rules, shown to the reader."""
from .roster import ACTIVE, is_emerging


def score(cand, rows, goals):
    active = [r for r in rows if r["status"] in ACTIVE]
    confirmed = [r for r in rows if r["status"] == "Confirmed"]
    targets = goals.get("pathway_targets") or {}
    points, reasons = 0, []

    have = sum(1 for r in active if r["pathway"] == cand["pathway"])
    target = targets.get(cand["pathway"])
    if target is not None and have < target:
        points += 3
        reasons.append(f"Fills a gap: {have} of {target} '{cand['pathway']}' speakers so far")

    share_goal = goals.get("emerging_share", 0.33)
    share_now = (sum(1 for r in active if is_emerging(r)) / len(active)) if active else 0.0
    if cand["emerging"] and share_now < share_goal:
        points += 2
        reasons.append(f"Emerging speaker; the lineup is at {share_now:.0%} against a {share_goal:.0%} goal")
    if cand.get("tier") == "established":
        points += 1
        reasons.append("Established track record without being famous")

    lineup_fields = {r["field"].lower() for r in active if r["field"]}
    new_fields = [f for f in cand["fields"] if f.lower() not in lineup_fields]
    if new_fields:
        points += 2
        reasons.append(f"Adds a field not yet on the lineup: {new_fields[0]}")

    cand_fields = {f.lower() for f in cand["fields"]}
    overlap = [r["name"] for r in confirmed
               if r["pathway"] == cand["pathway"] and r["field"].lower() in cand_fields]
    if overlap:
        points -= 2
        reasons.append(f"Overlaps with {overlap[0]} (same career path and field)")

    if cand["institution_type"] not in {r["institution_type"] for r in active}:
        points += 1
        reasons.append(f"Adds an institution type: {cand['institution_type']}")

    if len(cand["verified"]) < 3:
        points -= 1
        reasons.append("Few verified facts; read their page before deciding")
    return points, reasons
