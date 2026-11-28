"""Where a candidate is based, in the committee's four groups. Plain rules over the location the extractor reports.

Bay Area = the nine counties of the San Francisco Bay Area. Local speakers matter for travel cost and for
in-person formats, so the digest shows this for every candidate.
"""
BAY_AREA_COUNTIES = {"alameda", "contra costa", "marin", "napa", "san francisco", "san mateo", "santa clara",
                     "solano", "sonoma"}
US_NAMES = {"us", "usa", "u.s.", "u.s.a.", "united states", "united states of america"}
CA_NAMES = {"ca", "calif.", "california"}


def _clean(v):
    return " ".join(str(v or "").replace("County", "").replace("county", "").split()).strip()


def classify(loc):
    """loc: {city, county, state, country, basis}. Returns (group, detail), e.g. ("Bay Area", "Santa Clara County")."""
    loc = loc or {}
    country, state, county, city = (_clean(loc.get(k)) for k in ("country", "state", "county", "city"))
    if not country and not state:
        return "Unknown", "location not stated"
    in_us = country.lower() in US_NAMES or (not country and state)
    if not in_us:
        return "Out of country", country
    if state.lower() in CA_NAMES:
        if county.lower() in BAY_AREA_COUNTIES:
            return "Bay Area", f"{county} County"
        return "In state", f"{county} County" if county else (city or "California")
    return "Out of state", state or "state unknown"


def describe(loc):
    group, detail = classify(loc)
    basis = (loc or {}).get("basis")
    where = ", ".join(x for x in (_clean((loc or {}).get("city")), detail) if x and x not in detail)
    suffix = " (from the page)" if basis == "page" else " (from the institution's location)" if basis else ""
    return f"{group}: {where or detail}{suffix}"
