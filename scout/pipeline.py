"""One daily run, start to finish. Each step is a separate, testable function.

discover -> fetch -> extract (model A) -> quote check (code) -> judge (model B, other vendor)
-> career path (rules) -> visibility (Wikipedia, talks, citations, ORCID) -> fit (rules)
-> profile + invitation draft (writer) -> checker (code rules + judge) -> digest
"""
import datetime
import re
import time

from . import discover, enrich, fit, geo, judge, pathway, roster, writer
from .extract import extract
from .fetch import blocked
from .llm import BudgetExceeded
from .verify import name_on_page, norm, quote_found

FOLLOWUP_TEMPLATE = """Subject: Following up: Stanford Research Conference invitation

Dear {name},

I wanted to follow up on my note from {invited_on} inviting you to speak at the Stanford Research Conference.
I know schedules are full, so please feel free to say no. If a short talk, a panel spot or joining virtually
would be easier, we would be glad to arrange that, and if you know a colleague who might enjoy speaking to
undergraduate researchers, we would welcome the suggestion.

Thank you for considering it,
[YOUR NAME]"""

DECLINE_SUGGESTIONS = [
    "Ask whether they could suggest a colleague (a referral keeps the connection warm).",
    "Offer a virtual talk or a 10-minute short slot instead of a full session.",
    "Ask if you may invite them again for next year's conference, and note it in the roster.",
]


def assess(llm, fetcher, cand, rows, goals, use_enrich=True, enrich_client=None):
    """Turns one candidate URL into a checked profile, or returns {"skip": reason}."""
    page = fetcher.get(cand["url"])
    if not page or len(page["text"]) < 200:
        return {"skip": "page could not be fetched or had almost no text", "url": cand["url"]}
    ex = extract(llm, page["text"], cand["url"])
    if not ex["is_single_person_bio"] or not ex["name"]:
        return {"skip": "not a page about one person", "url": cand["url"]}
    if not name_on_page(ex["name"], page["text"]):
        return {"skip": f"extracted name '{ex['name']}' is not on the page", "url": cand["url"]}

    quote_ok = [c for c in ex["claims"] if quote_found(c["quote"], page["text"])]
    no_quote = [c for c in ex["claims"] if c not in quote_ok]
    title = page["text"].split("\n", 1)[0]
    labels = judge.judge(llm, quote_ok, page["text"], title)
    for c in quote_ok:
        c["label"], c["why"] = labels.get(c["id"], ("unsupported", "judge gave no label"))
    verified = [c for c in quote_ok if c["label"] == "supported"]
    partial = [c for c in quote_ok if c["label"] == "partial"]
    unsupported = [c for c in quote_ok if c["label"] == "unsupported"]

    path, path_why = pathway.derive(verified)
    fields = sorted({t.split(":", 1)[1].strip() for c in verified for t in c["tags"] if t.startswith("field:")})
    talks = sum(1 for c in verified if "talk" in c["tags"])
    current = next((c["claim"] for c in verified if "current" in c["tags"]), "")
    current = re.sub(r"^(current(ly)?( role)?:?\s*)", "", current, flags=re.I).strip()
    current = re.sub(r"^.{0,80}?\b(current role|currently)( is| works as)?:?\s+", "", current, flags=re.I).strip()

    wiki = cites = orcid = None
    if use_enrich:
        wiki = enrich.wikipedia(ex["name"], enrich_client)
        cites = enrich.citations(ex["name"], enrich_client)
        orcid = enrich.orcid_record(ex["name"], page["text"], enrich_client)
    tier = visibility_tier(wiki, cites, talks, ex["career_stage"])
    sector = current_sector(verified, ex["institution_type"])
    emerging = tier == "emerging"

    c = {
        "name": ex["name"], "url": cand["url"], "source": cand.get("source", ""),
        "source_label": cand.get("source_label", ""), "fetched_at": page["fetched_at"],
        "page_hash": page["hash"], "current_role": current, "career_stage": ex["career_stage"],
        "institution_type": ex["institution_type"], "pathway": path, "pathway_why": path_why,
        "fields": fields, "talks": talks, "wikipedia": wiki, "citations": cites, "orcid": orcid,
        "emerging": emerging, "tier": tier, "sector": sector, "lens": cand.get("lens", ""), "location": ex.get("location") or {},
        "location_text": geo.describe(ex.get("location")), "location_group": geo.classify(ex.get("location"))[0],
        "verified": verified, "partial": partial, "unsupported": unsupported,
        "no_quote": no_quote, "claims_total": len(ex["claims"]),
    }
    c["points"], c["reasons"] = fit.score(c, rows, goals)
    return c


def newest_year(claims, this_year):
    """The latest year (1950 to this year) mentioned in checked claims or their quotes, or None. Used to spot
    pages that are decades old (run 5 suggested someone from a 1986 hall-of-fame page whose newest date was 1984)."""
    years = []
    for c in claims:
        years += [int(y) for y in re.findall(r"\b(19[5-9]\d|20\d\d)\b", f"{c.get('claim', '')} {c.get('quote', '')}")]
        if isinstance(c.get("year"), int):
            years.append(c["year"])
    years = [y for y in years if 1950 <= y <= this_year]
    return max(years) if years else None


def mark_if_dated(c, this_year, max_age):
    """Warns (and takes 1 fit point off) when every year in the checked facts is older than max_age years.
    Only a warning: in run 6, skipping such people dropped 3 current staff profiles whose facts happened to
    mention only degree years (PNNL, ORNL, a 2024 spotlight), so the committee decides."""
    newest = newest_year(c["verified"], this_year)
    c["newest_year"] = newest
    if max_age and newest and newest < this_year - max_age:
        c["dated"] = True
        c["points"] -= 1
        c["reasons"].append(f"Newest year in their checked facts is {newest}; check the page is current")
    return c


def visibility_tier(wiki, citations, talks, stage):
    """well-known: has a Wikipedia page. established: a track record (mid or senior career, 300+ citations or
    3+ talks). emerging: early career with little public record. Shown to the committee; never a measure of worth."""
    if wiki is True:
        return "well-known"
    if stage in ("mid", "senior") or (citations or 0) >= 300 or talks >= 3:
        return "established"
    return "emerging"


SECTOR_ORDER = ("startup", "industry", "government", "nonprofit", "academia")
INSTITUTION_SECTOR = {"company": "industry", "startup": "startup", "nonprofit": "nonprofit", "government": "government",
                      "research university": "academia", "teaching university": "academia",
                      "community college": "academia", "international university": "academia"}


def current_sector(verified, institution_type):
    """The person's main sector now, from the checked 'current' claims (non-academic sectors win ties)."""
    now = {t.split(":", 1)[1] for c in verified if "current" in c["tags"] for t in c["tags"] if t.startswith("sector:")}
    for s in SECTOR_ORDER:
        if s in now:
            return s
    return INSTITUTION_SECTOR.get(institution_type, "other")


def draft_and_check(llm, cand, rows, goals):
    lineup = roster.lineup_text(rows)
    cand["draft"] = writer.write(llm, cand, lineup, goals)
    cand["issues"] = writer.check(llm, cand, cand["draft"], lineup, goals)
    return cand


def followups(rows, today):
    due = roster.followups(rows, today)
    for r in due:
        r["draft"] = FOLLOWUP_TEMPLATE.format(name=r["name"], invited_on=r["invited_on"])
    declines = [r for r in rows if r["status"] == "Declined" and "schedul" in r["decline_reason"].lower()]
    return due, declines


def ordered(noms, dir_people, searched):
    """Nominations first, then alternate directory people and search results for variety."""
    out = list(noms)
    for i in range(max(len(dir_people), len(searched))):
        out += dir_people[i:i + 1] + searched[i:i + 1]
    return out


def run(cfg, llm, searcher, fetcher, today=None, use_enrich=True, enrich_client=None):
    """Returns a result dict that digest.render turns into markdown. Never raises on budget stops."""
    base, goals = cfg["root"], cfg["goals"]
    caps = {"new_candidates": 5, "pages": 12, "queries": 6, "directories": 3, **(cfg.get("per_run") or {})}
    today = today or datetime.date.today()
    started = time.time()
    spend_before = {p: llm.spent(p) for p in ("hopscotch", "openai")}
    notes, skipped, harvest_log = [], [], []

    rows = roster.load(base / "data" / "roster.csv")
    cover, share = roster.coverage(rows, goals)
    seen = discover.load_seen(base)
    dnc = discover.load_do_not_contact(base)
    known = {norm(n) for n in roster.names(rows)} | {norm(n) for n in seen.get("names", [])}

    # ---- discover --------------------------------------------------------
    noms = discover.load_nominations(base)
    dir_people = []
    try:
        for d in discover.pick_directories(discover.load_sources(base), seen, caps["directories"]):
            # the hour, not the day, picks the page of a paged directory, so several runs on one day read different pages
            page = fetcher.get(discover.directory_url(d, today.toordinal() * 24 + datetime.datetime.now().hour))
            # date and time, so several runs on one day still rotate through the directories
            seen.setdefault("directories", {})[d["url"]] = f"{today.isoformat()}T{datetime.datetime.now(datetime.timezone.utc):%H:%M:%S}"
            if not page:
                harvest_log.append({"name": d["name"], "url": d["url"], "found": 0, "note": "could not fetch"})
                continue
            people, dropped = discover.harvest(llm, page, skip_urls=set(seen.get("urls", [])), seed=today.toordinal())
            harvest_log.append({"name": d["name"], "url": d["url"], "found": len(people), "dropped": len(dropped)})
            dir_people += [{**p, "source": "directory", "source_label": f"directory: {d['name']}"} for p in people]
    except BudgetExceeded as e:
        notes.append(f"Budget stop during directory harvesting: {e}")
    except Exception as e:  # e.g. a bad API key or network error: report it in the digest instead of crashing
        notes.append(f"Directory harvesting stopped: {type(e).__name__}: {str(e)[:200]}")

    gaps = discover.gap_paths(cover)
    fields_have = {r["field"] for r in rows if r["field"]}
    searched = []
    if searcher.name != "none" and caps["queries"] > 0:
        try:
            queries = discover.plan_queries(llm, gaps, fields_have, caps["queries"],
                                            goals.get("journeys") or goals.get("lenses") or [], today.toordinal(),
                                            goals.get("fields") or [])
        except BudgetExceeded as e:
            queries = []
            notes.append(f"Budget stop while planning searches: {e}")
        except Exception as e:
            queries = []
            notes.append(f"Search planning failed: {type(e).__name__}: {str(e)[:200]}")
        found = discover.search_candidates(searcher, queries)
        notes += [f"Search problem: {f['error']}" for f in found if "error" in f]
        searched = [f for f in found if "error" not in f]

    cands = discover.filter_candidates(ordered(noms, dir_people, searched),
                                       set(seen.get("urls", [])), known, dnc)

    # ---- assess ----------------------------------------------------------
    results, link_only, fetched, held = [], [], 0, []
    for cand in cands:
        if len(results) >= caps["new_candidates"] or fetched >= caps["pages"]:
            break
        if cand.get("source") == "nomination" and (not cand["url"] or blocked(cand["url"])):
            link_only.append(cand)  # e.g. a LinkedIn nomination: shown, never fetched
            continue
        fetched += 1
        try:
            c = assess(llm, fetcher, cand, rows, goals, use_enrich, enrich_client)
            if "skip" in c:
                skipped.append(c)
                seen.setdefault("urls", []).append(cand["url"])  # a definite "no": do not read it again
                continue
            min_facts = (goals.get("digest_mix") or {}).get("min_verified_facts") or 0
            if len(c["verified"]) < min_facts:
                skipped.append({"skip": f"{c['name']}: only {len(c['verified'])} checked fact(s) on their page "
                                        f"(digest needs {min_facts}); open the page by hand if interested",
                                "url": cand["url"]})
                seen.setdefault("urls", []).append(cand["url"])  # a thin page: do not pay to read it again
                continue
            mark_if_dated(c, today.year, (goals.get("digest_mix") or {}).get("max_page_age_years"))
            cap = (goals.get("digest_mix") or {}).get("emerging_max")
            if c["emerging"] and cap is not None and sum(r["emerging"] for r in results) >= cap:
                skipped.append({"skip": f"{c['name']} is emerging and today's digest already has {cap}; "
                                        "kept for a later digest", "url": cand["url"]})
                held.append((c, cand, f"{cap}-emerging cap"))
                continue  # not marked seen, so they can appear on another day
            per_sector = (goals.get("digest_mix") or {}).get("max_per_sector")
            if per_sector is not None and sum(r["sector"] == c["sector"] for r in results) >= per_sector:
                skipped.append({"skip": f"{c['name']} ({c['sector']}): today's digest already has {per_sector} "
                                        f"people from {c['sector']}; kept for a later digest", "url": cand["url"]})
                held.append((c, cand, f"{per_sector}-per-sector cap ({c['sector']})"))
                continue  # not marked seen
            if norm(c["name"]) in known or norm(c["name"]) in dnc:
                skipped.append({"skip": f"{c['name']} is already known or on the do-not-contact list", "url": cand["url"]})
                continue
            draft_and_check(llm, c, rows, goals)
        except BudgetExceeded as e:
            notes.append(f"Budget stop: {e}. Remaining candidates wait for the next run.")
            break
        except Exception as e:  # one bad page must not sink the run
            skipped.append({"skip": f"error: {type(e).__name__}: {str(e)[:200]}", "url": cand["url"]})
            continue
        known.add(norm(c["name"]))
        seen.setdefault("urls", []).append(cand["url"])
        seen.setdefault("names", []).append(c["name"])
        results.append(c)

    # Owner (Nov 28): every digest should have the full number of people. If the mix caps left it short, top it
    # up from the people held back by those caps (already read and checked), best fit first.
    for c, cand, why in sorted(held, key=lambda h: -h[0]["points"]):
        if len(results) >= caps["new_candidates"]:
            break
        if norm(c["name"]) in known or norm(c["name"]) in dnc:
            continue
        try:
            draft_and_check(llm, c, rows, goals)
        except BudgetExceeded as e:
            notes.append(f"Budget stop while topping up the digest: {e}")
            break
        except Exception:
            continue
        known.add(norm(c["name"]))
        seen.setdefault("urls", []).append(cand["url"])
        seen.setdefault("names", []).append(c["name"])
        results.append(c)
        skipped = [x for x in skipped if x.get("url") != cand["url"]]
        notes.append(f"Added {c['name']} above the {why} so the digest has {caps['new_candidates']} people")
    results.sort(key=lambda c: -c["points"])
    due, declines = followups(rows, today)
    spend_after = {p: llm.spent(p) for p in ("hopscotch", "openai")}
    return {
        "date": today.isoformat(), "candidates": results, "link_only": link_only, "skipped": skipped,
        "harvest": harvest_log, "coverage": cover, "emerging_share": share, "goals": goals,
        "forecast": roster.forecast(rows, goals.get("target_speakers", 8)), "followups": due,
        "declines": declines, "decline_suggestions": DECLINE_SUGGESTIONS, "notes": notes,
        "pages_fetched": fetched, "candidates_considered": len(cands), "seconds": round(time.time() - started, 1),
        "spend_run": {p: round(spend_after[p] - spend_before[p], 4) for p in spend_after},
        "spend_total": spend_after, "budget": cfg["budget"], "search_backend": searcher.name,
        "seen": seen,
    }

