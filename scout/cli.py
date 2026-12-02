"""Command line: python -m scout run | followups | status

run        the daily job (only between 15:00 and 16:59 Los Angeles time unless --force; once per day)
followups  print follow-ups due and the invitation forecast (no model calls, free)
status     print spend against the stops and lineup coverage (free)
"""
import argparse
import datetime
import json
import sys
import zoneinfo

from . import config, digest, discover, notify, pipeline, roster, search
from .fetch import Fetcher
from .llm import LLM

LA = zoneinfo.ZoneInfo("America/Los_Angeles")


def la_now():
    return datetime.datetime.now(LA)


def should_run(now, digest_path, force=False, last_run_date=None, skip_dates=()):
    """Scheduled runs go ahead from 15:00 until midnight Los Angeles time, once a day (the first trigger after 3pm
    that finds no digest for today). GitHub can start scheduled jobs hours late or drop one (Nov 28 and 29 started at
    18:59 and 19:22), so a strict 3-5pm window skipped both days; backup triggers in the workflow cover the evening."""
    if force:
        return True, "forced"
    if last_run_date and now.date() > last_run_date:
        return False, f"scheduled runs ended on {last_run_date} (last_run_date in config/goals.yaml)"
    if now.date() in set(skip_dates or ()):
        return False, f"{now.date()} is a skip date (skip_dates in config/goals.yaml)"
    if digest_path.exists():
        return False, f"today's digest already exists ({digest_path.name})"
    if now.hour < 15:
        return False, f"it is {now:%H:%M} in Los Angeles; the daily run starts at 15:00"
    return True, "scheduled"


def output_paths(base, today):
    """digests/<date>.md and runs/<date>.json; a forced extra run on the same day gets <date>-2, -3, ... so an
    earlier digest is never overwritten (run 5 would have replaced run 4's digest)."""
    stem, k = today.isoformat(), 2
    while (base / "digests" / f"{stem}.md").exists():
        stem, k = f"{today.isoformat()}-{k}", k + 1
    return base / "digests" / f"{stem}.md", base / "runs" / f"{stem}.json"


def summary(result):
    keep = ["date", "pages_fetched", "candidates_considered", "seconds", "spend_run", "spend_total",
            "search_backend", "notes"]
    out = {k: result[k] for k in keep}
    out["candidates"] = [{"name": c["name"], "url": c["url"], "pathway": c["pathway"], "emerging": c["emerging"],
                          "points": c["points"], "verified": len(c["verified"]), "partial": len(c["partial"]),
                          "dropped": len(c["no_quote"]) + len(c["unsupported"]), "claims": c["claims_total"],
                          "issues": len(c.get("issues") or []), "source": c["source"],
                          "tier": c.get("tier"), "sector": c.get("sector"), "location_group": c.get("location_group"),
                          "journey_searched": c.get("lens", "")} for c in result["candidates"]]
    out["skipped"] = result["skipped"]
    out["harvest"] = result["harvest"]
    return out


def cmd_run(args):
    cfg = config.load()
    base = cfg["root"]
    now = la_now()
    today = now.date()
    path = base / "digests" / f"{today.isoformat()}.md"
    end = cfg["goals"].get("last_run_date")
    end = datetime.date.fromisoformat(str(end)) if end else None
    skips = {datetime.date.fromisoformat(str(d)) for d in (cfg["goals"].get("skip_dates") or [])}
    ok, why = should_run(now, path, args.force, end, skips)
    if not ok:
        print(f"Not running: {why}.")
        return 0
    if args.no_search:
        cfg["search_backend"] = "none"
    if args.pages is not None:
        cfg["per_run"]["pages"] = args.pages
    llm = LLM(cfg)
    result = pipeline.run(cfg, llm, search.make(cfg, llm), Fetcher(), today=today, use_enrich=not args.no_enrich)
    md = digest.render(result)
    path, run_json = output_paths(base, today)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(md + "\n")
    discover.save_seen(base, result["seen"])
    runs = base / "runs"
    runs.mkdir(exist_ok=True)
    run_json.write_text(json.dumps(summary(result), indent=2) + "\n")
    print(f"Wrote {path.relative_to(base)}: {len(result['candidates'])} candidate(s); "
          f"cost this run {result['spend_run']}")
    if not args.no_notify:
        n = len(result["candidates"])
        title = f"Speaker digest {today.isoformat()}: {n} new candidate{'s' if n != 1 else ''}"
        owner = cfg["goals"].get("owner_github", "anjalist08")
        url = notify.create_issue(title, md, owner)
        print(f"Issue: {url}" if url else "No GitHub token here, so no issue was created.")
        print("Email sent." if notify.send_email(title, md) else "Email skipped (SMTP secrets not set).")
    return 0


def cmd_followups(args):
    cfg = config.load()
    rows = roster.load(cfg["root"] / "data" / "roster.csv")
    due, declines = pipeline.followups(rows, la_now().date())
    for f in due:
        print(f"--- {f['name']} ({f['days_waiting']} days)\n{f['draft']}\n")
    for d in declines:
        print(f"Scheduling decline: {d['name']}: " + " ".join(pipeline.DECLINE_SUGGESTIONS))
    print(json.dumps(roster.forecast(rows, cfg["goals"].get("target_speakers", 8)), indent=2))
    return 0


def cmd_status(args):
    cfg = config.load()
    llm = LLM(cfg)
    for p, limit in cfg["budget"].items():
        print(f"{p}: ${llm.spent(p):.2f} spent of the ${limit} stop (today ${llm.spent_today(p):.2f} "
              f"of ${cfg['daily_budget'].get(p, '-')})")
    rows = roster.load(cfg["root"] / "data" / "roster.csv")
    cover, share = roster.coverage(rows, cfg["goals"])
    for r in cover:
        print(f"  {r['pathway']}: {r['have']}/{r['target']}")
    print(f"  emerging share: {share:.0%}; search backend: {cfg['search_backend']}")
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(prog="scout", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run", help="the daily job")
    r.add_argument("--force", action="store_true", help="run now, even outside 15:00-16:59 LA or if today's digest exists")
    r.add_argument("--no-notify", action="store_true", help="write the digest but do not open an issue or email")
    r.add_argument("--no-search", action="store_true", help="directories and nominations only")
    r.add_argument("--no-enrich", action="store_true", help="skip Wikipedia, ORCID and Semantic Scholar")
    r.add_argument("--pages", type=int, help="override the per-run page cap")
    sub.add_parser("followups", help="follow-ups due and forecast (free)")
    sub.add_parser("status", help="spend and coverage (free)")
    args = p.parse_args(argv)
    return {"run": cmd_run, "followups": cmd_followups, "status": cmd_status}[args.cmd](args)


if __name__ == "__main__":
    sys.exit(main())
