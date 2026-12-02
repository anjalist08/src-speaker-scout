import datetime
import types
import zoneinfo

from scout import discover, notify
from scout.cli import output_paths, should_run
from tests.fakes import FakeFetcher, FakeLLM

LA = zoneinfo.ZoneInfo("America/Los_Angeles")


def test_harvest_keeps_only_names_and_links_on_the_page():
    page = FakeFetcher().get("https://example.org/spotlights")
    people, dropped = discover.harvest(FakeLLM(), page)
    assert [p["hint_name"] for p in people] == ["Jordan Rivera", "Sam Okafor"]
    assert len(dropped) == 2  # the invented person and the invented link


def test_filter_drops_social_seen_known_and_do_not_contact():
    cands = [{"url": "https://www.linkedin.com/in/x", "hint_name": "X", "source": "search"},
             {"url": "https://a.edu/p/", "hint_name": "A", "source": "search"},
             {"url": "https://a.edu/p", "hint_name": "A", "source": "search"},  # duplicate after cleaning
             {"url": "https://b.edu/p", "hint_name": "Known Person", "source": "search"},
             {"url": "https://c.edu/p", "hint_name": "No Thanks", "source": "search"},
             {"url": "https://d.edu/p", "hint_name": "D", "source": "search"},
             {"error": "boom", "query": "q"}]
    out = discover.filter_candidates(cands, {"https://d.edu/p"}, {"known person"}, {"no thanks"})
    assert [c["url"] for c in out] == ["https://a.edu/p"]


def test_query_plan_targets_gap_then_spreads_across_lenses():
    lenses = ["big tech research", "startup founder", "drug discovery", "environment", "business"]
    qs = discover.plan_queries(FakeLLM(), ["Industry to academia"], set(), 4, lenses, day_index=0)
    assert len(qs) == 4 and "previously worked" in qs[0][0] and qs[0][1].startswith("career path")
    assert [lens for _, lens in qs[1:]] == lenses[:3]


def test_lenses_rotate_by_day():
    lenses = list("abcdefg")
    assert discover.pick_lenses(lenses, 3, 0) == ["a", "b", "c"]
    assert discover.pick_lenses(lenses, 3, 1) == ["d", "e", "f"]
    assert discover.pick_lenses(lenses, 3, 2) == ["g", "a", "b"]


def test_directories_rotate_oldest_first():
    src = {"directories": [{"url": "a"}, {"url": "b"}, {"url": "c"}]}
    seen = {"directories": {"a": "2026-11-27", "b": "2026-11-20"}}
    assert [d["url"] for d in discover.pick_directories(src, seen, 2)] == ["c", "b"]


def test_schedule_window(tmp_path):
    missing = tmp_path / "none.md"
    assert should_run(datetime.datetime(2026, 11, 28, 15, 7, tzinfo=LA), missing)[0]
    assert not should_run(datetime.datetime(2026, 11, 28, 14, 7, tzinfo=LA), missing)[0]
    assert should_run(datetime.datetime(2026, 11, 29, 19, 22, tzinfo=LA), missing)[0]   # GitHub started it 4 h late
    assert should_run(datetime.datetime(2026, 11, 29, 23, 40, tzinfo=LA), missing)[0]
    existing = tmp_path / "today.md"
    existing.write_text("x")
    assert not should_run(datetime.datetime(2026, 11, 28, 16, 7, tzinfo=LA), existing)[0]
    assert should_run(datetime.datetime(2026, 11, 28, 9, 0, tzinfo=LA), existing, force=True)[0]


def test_scheduled_runs_stop_after_the_last_run_date(tmp_path):
    missing, end = tmp_path / "none.md", datetime.date(2026, 12, 9)
    assert should_run(datetime.datetime(2026, 12, 9, 15, 3, tzinfo=LA), missing, last_run_date=end)[0]
    ok, why = should_run(datetime.datetime(2026, 12, 10, 15, 3, tzinfo=LA), missing, last_run_date=end)
    assert not ok and "ended" in why
    assert should_run(datetime.datetime(2026, 12, 10, 15, 3, tzinfo=LA), missing, force=True, last_run_date=end)[0]


def test_skip_dates_pause_scheduled_runs(tmp_path):
    missing, skips = tmp_path / "none.md", {datetime.date(2026, 12, 3)}
    ok, why = should_run(datetime.datetime(2026, 12, 3, 15, 3, tzinfo=LA), missing, skip_dates=skips)
    assert not ok and "skip date" in why
    assert should_run(datetime.datetime(2026, 12, 5, 15, 3, tzinfo=LA), missing, skip_dates=skips)[0]
    assert should_run(datetime.datetime(2026, 12, 3, 15, 3, tzinfo=LA), missing, force=True, skip_dates=skips)[0]


class Resp:
    def __init__(self, code, data=None):
        self.status_code, self._data = code, data or {}

    def json(self):
        return self._data

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(self.status_code)


def test_issue_is_assigned_and_retries_without_label():
    posts = []

    def post(url, headers, json):
        posts.append(json)
        return Resp(422) if "labels" in json else Resp(201, {"html_url": "https://github.com/o/r/issues/1"})

    url = notify.create_issue("t", "body", "anjalist08", repo="o/r", token="t", client=types.SimpleNamespace(post=post))
    assert url.endswith("/1") and posts[0]["assignees"] == ["anjalist08"] and "labels" not in posts[1]


def test_no_issue_without_token(monkeypatch):
    monkeypatch.delenv("GITHUB_REPOSITORY", raising=False)
    assert notify.create_issue("t", "b", "x", token=None) is None


def test_email_skips_quietly_and_sends_when_configured():
    assert notify.send_email("s", "b", env={}) is False
    sent = []

    class SMTP:
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def login(self, u, p):
            sent.append(u)

        def send_message(self, m):
            sent.append(m["To"])

    env = {"SMTP_USER": "me@example.com", "SMTP_PASSWORD": "app-pass", "EMAIL_TO": "me@example.com"}
    assert notify.send_email("s", "b", env=env, smtp_factory=SMTP) and sent == ["me@example.com", "me@example.com"]


def test_journey_field_pairs_change_daily():
    journeys, fields = ["j0", "j1", "j2", "j3"], ["f0", "f1", "f2", "f3", "f4", "f5", "f6"]
    day0 = discover.pick_pairs(journeys, fields, 2, 0)
    day1 = discover.pick_pairs(journeys, fields, 2, 1)
    assert [j for j, _ in day0] == ["j0", "j1"] and [j for j, _ in day1] == ["j2", "j3"]
    assert day0 != day1 and all(f in fields for _, f in day0 + day1)


def test_harvest_hides_seen_links_and_shuffles_by_seed():
    page = FakeFetcher().get("https://example.org/spotlights")
    seen_url = "https://example.edu/people/jordan-rivera"
    prompts = []

    class Spy(FakeLLM):
        def json(self, role, system, user, max_tokens=0):
            prompts.append(user)
            return super().json(role, system, user, max_tokens)

    discover.harvest(Spy(), page, skip_urls={seen_url}, seed=1)
    links_part = prompts[0].split("<links>")[1]
    assert seen_url not in links_part and "shuffled on purpose" in prompts[0]
    discover.harvest(Spy(), page)
    assert seen_url in prompts[1].split("<links>")[1] and "shuffled" not in prompts[1]


def test_merge_seen_keeps_both_sides():
    import importlib.util, pathlib
    spec = importlib.util.spec_from_file_location("merge_seen", pathlib.Path(__file__).parent.parent / "tools" / "merge_seen.py")
    ms = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ms)
    theirs = {"urls": ["a"], "names": ["A"], "directories": {"d1": "2026-11-27", "d2": "2026-11-28"}}
    mine = {"urls": ["b"], "names": ["B"], "directories": {"d1": "2026-11-29"}}
    out = ms.merge(theirs, mine)
    assert out["urls"] == ["a", "b"] and out["names"] == ["A", "B"]
    assert out["directories"] == {"d1": "2026-11-29", "d2": "2026-11-28"}


def test_extra_forced_run_does_not_overwrite_todays_digest(tmp_path):
    day = datetime.date(2026, 11, 28)
    md, js = output_paths(tmp_path, day)
    assert md.name == "2026-11-28.md" and js.name == "2026-11-28.json"
    md.parent.mkdir()
    md.write_text("first")
    md2, js2 = output_paths(tmp_path, day)
    assert md2.name == "2026-11-28-2.md" and js2.name == "2026-11-28-2.json"


def test_paged_directory_reads_a_different_page_each_day():
    d = {"url": "https://x.org/authors", "pages": 3}
    urls = [discover.directory_url(d, day) for day in range(6)]
    assert urls[:3] == ["https://x.org/authors", "https://x.org/authors?page=2", "https://x.org/authors?page=3"]
    assert urls[3:] == urls[:3]
    assert discover.directory_url({"url": "https://y.org/p"}, 5) == "https://y.org/p"


def test_directory_choice_mixes_kinds_and_includes_a_non_academic_one():
    src = {"directories": [{"url": f"u{i}", "kind": k} for i, k in enumerate(
        ["career_stories", "stanford", "stanford", "fellowship", "college", "industry_lab", "industry_lab"])]}
    seen = {"directories": {f"u{i}": "2026-11-28" for i in range(7)}}  # all read today: a tie
    picked = discover.pick_directories(src, seen, 3)
    kinds = [d["kind"] for d in picked]
    assert "industry_lab" in kinds and len(set(kinds)) == 3
    seen["directories"]["u5"] = "2026-11-28T18:00:00"  # the first industry lab was just read
    assert discover.pick_directories(src, seen, 3)[0]["url"] == "u6"  # so the other one takes its turn
