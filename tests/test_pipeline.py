"""End to end on fixture pages with fake models: no network, no cost."""
import datetime
import pathlib
import shutil

import yaml

from scout import digest, pipeline
from tests.fakes import FakeFetcher, FakeLLM, FakeSearch

ROOT = pathlib.Path(__file__).resolve().parent.parent


def setup(tmp_path, sources=True, roster_rows=""):
    (tmp_path / "data").mkdir()
    shutil.copy(ROOT / "config" / "goals.yaml", tmp_path / "goals.yaml")
    goals = yaml.safe_load((tmp_path / "goals.yaml").read_text())
    (tmp_path / "data" / "roster.csv").write_text(
        "name,status,pathway,field,career_stage,emerging,institution_type,invited_on,replied_on,decline_reason,notes,source_url\n"
        + roster_rows)
    if sources:
        (tmp_path / "data" / "sources.yaml").write_text(yaml.safe_dump(
            {"directories": [{"name": "Spotlights", "url": "https://example.org/spotlights", "kind": "college"}]}))
    goals.setdefault("digest_mix", {})["min_verified_facts"] = 0  # fixture pages are short; tested on its own below
    return {"root": tmp_path, "goals": goals, "budget": goals["budget"], "per_run": goals["per_run"]}


def test_end_to_end_directory_run(tmp_path):
    cfg = setup(tmp_path)
    llm, fetcher = FakeLLM(), FakeFetcher()
    r = pipeline.run(cfg, llm, FakeSearch(), fetcher, today=datetime.date(2026, 11, 28), use_enrich=False)
    names = [c["name"] for c in r["candidates"]]
    assert sorted(names) == ["Jordan Rivera", "Sam Okafor"]
    assert "https://www.linkedin.com/in/someone" not in fetcher.got  # social networks are never fetched

    rivera = next(c for c in r["candidates"] if c["name"] == "Jordan Rivera")
    assert rivera["pathway"] == "Industry to academia"
    assert len(rivera["verified"]) == 4 and len(rivera["no_quote"]) == 1  # invented MacArthur claim dropped

    md = digest.render(r)
    assert "MacArthur" not in md          # invented fact never reaches the committee
    assert "Nobel" not in md              # planted instruction never reaches the committee
    assert "$5,000" not in md
    assert "Nothing in this digest has been sent" in md
    assert r["seen"]["directories"]["https://example.org/spotlights"].startswith("2026-11-28T")


def test_search_results_and_seen_pages_are_not_repeated(tmp_path):
    cfg = setup(tmp_path, sources=False)
    search = FakeSearch(["https://example.edu/people/jordan-rivera", "https://example.edu/missing"])
    r = pipeline.run(cfg, FakeLLM(), search, FakeFetcher(), today=datetime.date(2026, 11, 28), use_enrich=False)
    assert [c["name"] for c in r["candidates"]] == ["Jordan Rivera"]
    assert any("could not be fetched" in s["skip"] for s in r["skipped"])
    # second run with the saved seen list finds nothing new
    import json
    (tmp_path / "data" / "seen.json").write_text(json.dumps(r["seen"]))
    r2 = pipeline.run(cfg, FakeLLM(), search, FakeFetcher(), today=datetime.date(2026, 11, 29), use_enrich=False)
    assert r2["candidates"] == []


def test_roster_people_are_not_suggested_again_and_followups_appear(tmp_path):
    rows = ("Jordan Rivera,Confirmed,Industry to academia,environmental engineering,early,yes,teaching university,,,,,\n"
            "Pat Doe,Invited,Academia,history,senior,no,research university,2026-11-01,,,,\n")
    cfg = setup(tmp_path, roster_rows=rows)
    r = pipeline.run(cfg, FakeLLM(), FakeSearch(), FakeFetcher(), today=datetime.date(2026, 11, 28), use_enrich=False)
    assert "Jordan Rivera" not in [c["name"] for c in r["candidates"]]
    assert [f["name"] for f in r["followups"]] == ["Pat Doe"]
    assert "Pat Doe" in digest.render(r)


def test_caps_limit_work(tmp_path):
    cfg = setup(tmp_path)
    cfg["per_run"] = {**cfg["per_run"], "new_candidates": 1}
    r = pipeline.run(cfg, FakeLLM(), FakeSearch(), FakeFetcher(), today=datetime.date(2026, 11, 28), use_enrich=False)
    assert len(r["candidates"]) == 1


def test_api_failure_during_harvest_is_reported_not_crashing(tmp_path):
    cfg = setup(tmp_path)

    class Broken(FakeLLM):
        def json(self, role, system, user, max_tokens=1500):
            if "directory web page" in system:
                raise ConnectionError("Illegal header value")
            return super().json(role, system, user, max_tokens)

    r = pipeline.run(cfg, Broken(), FakeSearch(), FakeFetcher(), today=datetime.date(2026, 11, 28), use_enrich=False)
    assert any("Directory harvesting stopped" in n for n in r["notes"])
    assert "Illegal header value" in digest.render(r)


def test_digest_caps_emerging_people(tmp_path):
    cfg = setup(tmp_path)
    cfg["goals"]["digest_mix"] = {"emerging_max": 1}
    r = pipeline.run(cfg, FakeLLM(), FakeSearch(), FakeFetcher(), today=datetime.date(2026, 11, 28), use_enrich=False)
    assert sum(c["emerging"] for c in r["candidates"]) <= 1 or any("emerging cap" in n for n in r["notes"])
    held = [s for s in r["skipped"] if "kept for a later digest" in s["skip"]]
    assert all(s["url"] not in r["seen"].get("urls", []) for s in held)  # held back, not marked seen


def test_sector_cap_and_glance_list(tmp_path):
    cfg = setup(tmp_path)
    cfg["goals"]["digest_mix"] = {"max_per_sector": 1}
    r = pipeline.run(cfg, FakeLLM(), FakeSearch(), FakeFetcher(), today=datetime.date(2026, 11, 28), use_enrich=False)
    # both fixture people are in academia: the second is held by the cap, then added back because the digest is short
    assert len(r["candidates"]) == 2
    assert any("above the 1-per-sector cap" in n for n in r["notes"])
    md = digest.render(r)
    assert md.index("## At a glance") < md.index("## Details")
    assert "1. **" in md.split("## Details")[0]


def test_thin_pages_are_left_out_and_not_read_again(tmp_path):
    cfg = setup(tmp_path)
    base = pipeline.run(cfg, FakeLLM(), FakeSearch(), FakeFetcher(), today=datetime.date(2026, 11, 28), use_enrich=False)
    counts = {c["name"]: len(c["verified"]) for c in base["candidates"]}
    need = max(counts.values())  # the person with the most checked facts passes; anyone with fewer is left out
    (tmp_path / "second").mkdir()
    cfg2 = setup(tmp_path / "second")
    cfg2["goals"]["digest_mix"]["min_verified_facts"] = need
    r = pipeline.run(cfg2, FakeLLM(), FakeSearch(), FakeFetcher(), today=datetime.date(2026, 11, 28), use_enrich=False)
    kept = [c["name"] for c in r["candidates"]]
    assert kept == [n for n, k in counts.items() if k >= need]
    thin = [s for s in r["skipped"] if "checked fact" in s["skip"]]
    assert len(thin) == sum(k < need for k in counts.values()) >= 1
    assert all(s["url"] in r["seen"]["urls"] for s in thin)
