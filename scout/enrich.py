"""Extra public signals about a candidate, from structured sources with official APIs (no keys needed).

- ORCID: the person's own record of jobs and degrees with dates. Names are not unique, so a record is used
  only when exactly one ORCID profile has that name AND one of its organisations also appears on the bio page.
- Semantic Scholar: citation count, a rough sign of how well known someone is in research.
- Wikipedia: does an article with this exact name exist (with retries, since the API rate-limits)?

All three are shown to the reader as context. None is used to rank people by worth.
"""
import time
import urllib.parse

import httpx

from .fetch import UA
from .verify import norm

ORCID = "https://pub.orcid.org/v3.0"


def _client(client=None):
    return client or httpx.Client(headers={"User-Agent": UA, "Accept": "application/json"}, timeout=20, follow_redirects=True)


def _get(client, url, params=None, tries=4):
    """GET with a short backoff on rate limits. Returns the response, or None on failure."""
    for i in range(tries):
        try:
            r = client.get(url, params=params)
        except Exception:
            r = None
        if r is not None and r.status_code != 429:
            return r
        time.sleep(2.0 * (i + 1))
    return None


def split_name(name):
    parts = name.replace(",", " ").split()
    parts = [p for p in parts if p.lower().rstrip(".") not in {"dr", "prof", "professor", "phd", "md"}]
    if len(parts) < 2:
        return None, None
    return parts[0], parts[-1]


def _year(d):
    try:
        return int(d["year"]["value"])
    except (TypeError, KeyError, ValueError):
        return None


def _affiliations(client, orcid_id, kind):
    r = _get(client, f"{ORCID}/{orcid_id}/{kind}s")
    if r is None or r.status_code != 200:
        return []
    out = []
    for group in r.json().get("affiliation-group") or []:
        for s in group.get("summaries") or []:
            item = s.get(f"{kind}-summary") or {}
            org = (item.get("organization") or {}).get("name") or ""
            out.append({
                "kind": kind,
                "organization": org,
                "role": item.get("role-title") or "",
                "department": item.get("department-name") or "",
                "start": _year(item.get("start-date")),
                "end": _year(item.get("end-date")),
            })
    return out


def orcid_record(name, page_text, client=None):
    """Returns {orcid_id, url, timeline:[...]} or None when no single, page-consistent match exists."""
    first, last = split_name(name)
    if not first:
        return None
    client = _client(client)
    r = _get(client, f"{ORCID}/expanded-search/",
             params={"q": f'given-names:"{first}" AND family-name:"{last}"', "rows": 3})
    if r is None or r.status_code != 200:
        return None
    results = r.json().get("expanded-result") or []
    if len(results) != 1:
        return None  # nobody, or several people with this name: too risky to guess
    orcid_id = results[0]["orcid-id"]
    timeline = _affiliations(client, orcid_id, "employment") + _affiliations(client, orcid_id, "education")
    page = norm(page_text)
    orgs = {t["organization"] for t in timeline if t["organization"]}
    orgs |= set(results[0].get("institution-name") or [])
    if not any(norm(o) in page for o in orgs if len(o) > 3):
        return None  # same name, but nothing ties this record to the bio page
    timeline.sort(key=lambda t: (t["start"] or 0))
    return {"orcid_id": orcid_id, "url": f"https://orcid.org/{orcid_id}", "timeline": timeline}


def timeline_text(rec, limit=6):
    rows = []
    for t in rec["timeline"][-limit:]:
        when = f"{t['start'] or '?'}-{t['end'] or 'now'}" if t["kind"] == "employment" else f"{t['end'] or t['start'] or '?'}"
        what = ", ".join(x for x in (t["role"], t["department"], t["organization"]) if x)
        rows.append(f"{when}: {what}" + (" (education)" if t["kind"] == "education" else ""))
    return rows


def citations(name, client=None):
    """Citation count of the top Semantic Scholar author match, or None. Same-name people make this rough."""
    client = _client(client)
    r = _get(client, "https://api.semanticscholar.org/graph/v1/author/search",
             params={"query": name, "fields": "name,citationCount", "limit": 1})
    if r is None or r.status_code != 200:
        return None
    data = r.json().get("data") or []
    if not data or norm(data[0].get("name", "")).split()[-1:] != norm(name).split()[-1:]:
        return None
    return data[0].get("citationCount")


def wikipedia(name, client=None):
    """True or False when the check succeeds, None when it cannot tell."""
    client = _client(client)
    time.sleep(1.0)  # Wikimedia asks automated clients to keep request rates low
    title = urllib.parse.quote(name.strip().replace(" ", "_"))
    r = _get(client, f"https://en.wikipedia.org/api/rest_v1/page/summary/{title}")
    if r is None:
        return None
    if r.status_code == 404:
        return False
    if r.status_code != 200:
        return None
    return r.json().get("type") != "disambiguation"
