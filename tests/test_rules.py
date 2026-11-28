"""Plain-code rules: quote check, career paths, roster math, fit and promise checks."""
import datetime

from scout import fit, pathway, roster, writer
from scout.verify import name_on_page, quote_found

PAGE = "Dr. Lee joined Acme Corp in 2010.  She “returned to” Stanford — as a lecturer."


def test_quote_exact_and_normalised():
    assert quote_found("Dr. Lee joined Acme Corp in 2010", PAGE)
    assert quote_found('She "returned to" Stanford - as a lecturer', PAGE)  # curly quotes, dash, spacing


def test_quote_rejects_invented_and_short():
    assert not quote_found("Dr. Lee founded Acme Corp in 2010", PAGE)
    assert not quote_found("joined Acme", PAGE)  # too short to prove anything


def test_name_on_page():
    assert name_on_page("Lee", PAGE) and not name_on_page("Kim", PAGE)


def c(tags, year=None):
    return {"claim": "x", "quote": "x", "tags": tags, "year": year}


def test_pathways():
    assert pathway.derive([c(["current", "sector:academia"])])[0] == "Academia"
    assert pathway.derive([c(["current", "sector:academia"]), c(["sector:industry"], 2005)])[0] == "Industry to academia"
    assert pathway.derive([c(["current", "sector:industry"]), c(["sector:academia"], 2001)])[0] == "Academia to industry"
    assert pathway.derive([c(["current", "sector:academia"]), c(["sector:academia"], 1990),
                           c(["sector:industry"], 2000)])[0] == "Academia-industry-academia"
    assert pathway.derive([c(["current", "sector:academia", "sector:startup"])])[0] == "Academia and startup"
    assert pathway.derive([c(["left_school"]), c(["degree:phd"])])[0] == "Left school, later PhD"
    assert pathway.derive([c(["left_school"]), c(["current", "sector:startup"])])[0] == "Left school, founder"
    assert pathway.derive([])[0] == "Other"


def row(**kw):
    base = {k: "" for k in roster.FIELDS}
    base.update(kw)
    return base


def test_followups_after_seven_days_only():
    today = datetime.date(2026, 11, 28)
    rows = [row(name="A", status="Invited", invited_on="2026-11-20"),
            row(name="B", status="Invited", invited_on="2026-11-25"),
            row(name="C", status="Invited", invited_on="2026-11-01", replied_on="2026-11-02")]
    assert [r["name"] for r in roster.followups(rows, today)] == ["A"]


def test_forecast_uses_assumed_rate_until_three_replies():
    f = roster.forecast([row(status="Confirmed")], 8)
    assert f["rate_is_assumed"] and f["invites_needed"] == 28  # 7 open slots / 0.25
    rows = [row(status="Confirmed")] * 2 + [row(status="Declined", decline_reason="scheduling")] * 2
    f = roster.forecast(rows, 8)
    assert not f["rate_is_assumed"] and f["rate"] == 0.5 and f["invites_needed"] == 12
    assert f["scheduling_declines"] == 2


GOALS = {"pathway_targets": {"Industry to academia": 1, "Academia": 1}, "emerging_share": 0.33}


def cand(**kw):
    base = {"pathway": "Industry to academia", "emerging": True, "fields": ["water"],
            "institution_type": "community college", "verified": [1, 2, 3]}
    base.update(kw)
    return base


def test_fit_rewards_gaps_and_explains():
    points, reasons = fit.score(cand(), [], GOALS)
    assert points == 3 + 2 + 2 + 1 and len(reasons) == 4


def test_fit_penalises_overlap_and_thin_pages():
    rows = [row(name="Z", status="Confirmed", pathway="Industry to academia", field="water",
                institution_type="community college", emerging="yes")]
    points, reasons = fit.score(cand(verified=[1]), rows, GOALS)
    assert any("Overlaps with Z" in r for r in reasons) and any("Few verified" in r for r in reasons)


def test_promise_rules():
    flagged = writer.code_checks("We will pay a $500 honorarium on April 12 in Room 101. We guarantee it.")
    assert len(flagged) >= 4
    assert writer.code_checks("We hope you can join us during [DATE WINDOW]. [HONORARIUM DETAILS]") == []


def test_location_groups():
    from scout import geo
    assert geo.classify({"city": "Palo Alto", "county": "Santa Clara", "state": "CA", "country": "USA"}) == ("Bay Area", "Santa Clara County")
    assert geo.classify({"county": "Los Angeles County", "state": "California", "country": "United States"}) == ("In state", "Los Angeles County")
    assert geo.classify({"state": "Massachusetts", "country": "USA"}) == ("Out of state", "Massachusetts")
    assert geo.classify({"city": "London", "country": "United Kingdom"}) == ("Out of country", "United Kingdom")
    assert geo.classify({})[0] == "Unknown"
    assert "from the page" in geo.describe({"county": "Marin", "state": "CA", "country": "US", "basis": "page"})


def test_visibility_tiers():
    from scout.pipeline import visibility_tier
    assert visibility_tier(True, 10, 0, "early") == "well-known"
    assert visibility_tier(False, 5, 0, "senior") == "established"
    assert visibility_tier(False, 800, 0, "early") == "established"
    assert visibility_tier(False, 3, 1, "early") == "emerging"
    assert visibility_tier(None, None, 0, "unknown") == "emerging"


def test_newest_year_spots_old_pages():
    from scout.pipeline import newest_year
    old = [{"claim": "Full Professor", "quote": "He was promoted to a Full Professor in 1983"},
           {"claim": "Lab director", "quote": "Director of the Laboratory since 1984", "year": 1984}]
    assert newest_year(old, 2026) == 1984
    assert newest_year([{"claim": "Professor", "quote": "joined in 2019"}] + old, 2026) == 2019
    assert newest_year([{"claim": "Professor", "quote": "no dates here"}], 2026) is None
    assert newest_year([{"claim": "x", "quote": "by 2050 we hope"}], 2026) is None  # future years ignored


def test_dated_pages_get_a_warning_not_a_skip():
    from scout.pipeline import mark_if_dated
    old = {"verified": [{"claim": "PhD", "quote": "earned a PhD in 1998"}], "points": 5, "reasons": []}
    mark_if_dated(old, 2026, 15)
    assert old["dated"] and old["points"] == 4 and "check the page is current" in old["reasons"][-1]
    new = {"verified": [{"claim": "Joined", "quote": "joined the lab in 2019"}], "points": 5, "reasons": []}
    mark_if_dated(new, 2026, 15)
    assert not new.get("dated") and new["points"] == 5


def test_name_on_page_accepts_surname_first_but_not_invented_names():
    from scout.verify import name_on_page
    page = "Law, Debra | People | San Jose State University\nAssistant Professor, Nursing"
    assert name_on_page("Debra Law", page)
    assert name_on_page("Debra J. Law", page)          # a middle initial the page leaves out
    assert not name_on_page("Debra Lawson", page)      # whole words only
    assert not name_on_page("Maria Law", page)         # every part must be there
