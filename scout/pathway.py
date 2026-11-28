"""Fixed rules turn verified career facts into a career-path label. No model involved."""

PATHS = [
    "Academia",
    "Industry to academia",
    "Academia to industry",
    "Academia-industry-academia",
    "Academia and startup",
    "Left school, later PhD",
    "Left school, founder",
    "Other",
]
NON_ACADEMIC = {"industry", "startup", "government", "nonprofit"}


def _sectors(claim):
    return {t.split(":", 1)[1] for t in claim.get("tags", []) if t.startswith("sector:")}


def derive(claims):
    """claims: verified claims only. Returns (pathway, explanation)."""
    tags = lambda c: c.get("tags", [])
    left = any("left_school" in tags(c) for c in claims)
    phd = any("degree:phd" in tags(c) for c in claims)
    current = set().union(*[_sectors(c) for c in claims if "current" in tags(c)] or [set()])
    past = set().union(*[_sectors(c) for c in claims if "current" not in tags(c)] or [set()])
    dated = sorted((c for c in claims if c.get("year") and _sectors(c) and "current" not in tags(c)),
                   key=lambda c: c["year"])
    first_dated = next(iter(_sectors(dated[0])), None) if dated else None
    why = f"current: {', '.join(sorted(current)) or 'unknown'}; past: {', '.join(sorted(past)) or 'unknown'}"

    if left and phd:
        return "Left school, later PhD", why + "; left a program, later earned a PhD"
    if left and "startup" in current | past:
        return "Left school, founder", why + "; left a program and founded a company"
    if "academia" in current and current & {"startup", "industry"}:
        return "Academia and startup", why
    if "academia" in current and past & NON_ACADEMIC:
        if first_dated == "academia":
            return "Academia-industry-academia", why
        return "Industry to academia", why
    if current & NON_ACADEMIC and "academia" in past:
        return "Academia to industry", why
    if current == {"academia"} and not past & NON_ACADEMIC:
        return "Academia", why
    return "Other", why
