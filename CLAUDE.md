# SRC Speaker Scout: handoff for Claude Code

Read this first. It carries everything decided so far in an earlier Claude session.

## Who and what

- Owner: a member of the Stanford Research Conference (SRC) committee, run by the Stanford Undergraduate
  Research Association. The conference is in **April 2027**.
- This repo is also their **CS193T final project**. Showcase (poster session): **Mon Nov 30, 2026 at 4pm PT**.
  A pre-showcase TA meeting reviews the implementation on **Sun Nov 29, 2026**.
- The course encourages vibe coding and AI-written code. The owner must still be able to explain every part.
- Project plan (claude.ai doc): https://claude.ai/artifact/19Jcnf12bFdCResKbcojsD
- Committee planner page (claude.ai): https://claude.ai/artifact/19Tj8TpTro2dEdo2x3aQjY

## Reference files in this repo

- `docs/course/final-project-rubric.pdf`: how the project is graded (Technical, Ethics, Context, 1 to 4 each;
  composite of 8 or more to pass, plus TA meeting, poster and 3 to 5 minute talk). Aim for 4 in every category.
- `docs/course/final-project-early-advice.txt`: the instructor's guidance, including the ethics questions.
- `docs/project-plan.md`: the full project plan exported from the doc (rubric audit line by line, ethics tables,
  experiments, poster plan). Its timeline assumed 12 days and is out of date: follow the timeline below.
  If this file is missing, ask the owner to export it from the plan doc.
- `docs/reference/hopscotch-models.pdf`: every model the Hopscotch key can call, with prices.
- `planner/index.html` and `planner/seed-data.json`: source of the SRC Planning Desk page (speakers, venues,
  workshops, Stanford approval checklist) and the starting data loaded into it. Kept for reference; the agent
  itself does not depend on it.
- GitHub: https://github.com/anjalist08/src-speaker-scout (owner username `anjalist08`; use it as the issue
  assignee). The earlier session could read but not push to it.

## What the agent does

Every day at **3pm America/Los_Angeles** a GitHub Action:

1. Finds candidate speakers from directory pages, nominations and web search, aimed at career paths the
   lineup is missing and at **emerging speakers** (not famous, few past talks).
2. Fetches each public bio page politely (robots.txt, user agent, delay, no social networks).
3. Extractor model pulls claims, each with an exact quote from the page.
4. Code checks every quote really appears on the page (verify.py). Claims that fail are dropped.
5. Judge model from **another vendor** labels each claim supported, partial or unsupported.
6. Code derives the career path (pathway.py) and visibility (Wikipedia check plus talks mentioned).
7. Code scores fit against the current lineup in data/roster.csv (fit.py) and explains why.
8. Writer model drafts: what they do, why they fit, how they complement the confirmed speakers, and a
   tailored invitation email. A checker (code rules plus the judge) flags unsupported claims and any
   promise of money, dates, rooms or travel.
9. Adds follow-ups: invited 7+ days with no reply gets one polite follow-up draft; scheduling declines get
   suggestions (ask for a referral, offer virtual or a short slot, keep for next year); a forecast of how many
   more invitations are needed at the current acceptance rate.
10. Posts the digest as a **GitHub issue assigned to the owner** and sends it by **email**, commits
    digests/YYYY-MM-DD.md, data/seen.json and runs/spend.json.

The agent **never contacts speakers**. A person reviews and sends every email.

## Decisions already made

- Runs in **GitHub Actions** (no local install needed). Repo stays **private** until after the showcase;
  later publish a public copy without data/, digests/ and issues.
- Schedule: GitHub cron is UTC, so schedule `7 22,23 * * *` and have the code run only when local LA time
  is 15:00 to 16:59 and today's digest does not exist yet (handles daylight saving and cron delays).
  Also allow manual runs with `workflow_dispatch` for the showcase demo.
- Email: GitHub emails the assignee of the issue. Also send directly over SMTP when these secrets exist:
  `SMTP_HOST` (default smtp.gmail.com), `SMTP_PORT` (465), `SMTP_USER`, `SMTP_PASSWORD` (a Gmail app
  password), `EMAIL_TO`. Skip quietly if missing.
- Secrets in GitHub (Settings, Secrets and variables, Actions): `HOPSCOTCH_API_KEY`, `OPENAI_API_KEY`,
  `TAVILY_API_KEY`, plus the SMTP ones. **Never** put a key in code, chat, commits or logs.
- Models through Hopscotch (OpenAI-compatible, base URL https://api.hopscotchlabs.ai/v1):
  extractor and writer `anthropic/claude-haiku-5-5` ($0.10 / $0.50 per 1M tokens), judge
  `openai-main/gpt-6-luna` ($0.10 / $0.50; confirmed on Hopscotch Nov 28: `openai/gpt-6-luna` is rejected),
  comparison only `anthropic/claude-sonnet-5-5` ($2 / $10). No Opus or Fable models.
- Budget: Hopscotch key limit **$25**; code stops at $20 (config/goals.yaml). OpenAI key has **$100 of credit and
  no spend limit on OpenAI's side**, so the code must never let it pass $100: it stops at **$75** total (owner's choice) and $5 a
  day, checks each call's worst-case cost before sending it, prices pessimistically, and keeps one ledger in
  runs/spend.json (committed, shared by Actions and Claude sessions). Use it until that stop for search and setup.
  The Monday demo uses a separate new key.
- Search: `tavily` when `TAVILY_API_KEY` exists (free 1,000 credits a month), else OpenAI Responses API
  `web_search` (about $0.01 per call plus tokens; cap `max_tool_calls`), else none. Freestyle is not needed.
- Diversity means career path, field, career stage, sector and institution type. The tool must **not**
  guess gender, race or other identity.

## Files

Done (written, not yet run against real APIs):
- `scout/config.py`, `scout/llm.py` (cache, cost log, budget stop), `scout/fetch.py`, `scout/extract.py`,
  `scout/verify.py`, `scout/judge.py`, `scout/pathway.py`, `scout/roster.py`, `scout/fit.py`,
  `scout/writer.py`, `scout/search.py`

To do, in this order:
1. `scout/discover.py`: query planning from gaps (templates plus planner model asking for bio-page
   phrasing like "previously worked at", "returned to", lecturers, postdocs, alumni spotlights, community
   colleges; never famous names), directory harvesting (model lists people and profile links; keep only names
   on the page and links present in the page), nominations from data/nominations.csv, URL filtering and dedupe.
2. `scout/digest.py` and `scout/notify.py` (markdown digest, SMTP email).
3. `scout/pipeline.py`, `scout/cli.py`, `scout/__main__.py` (`python -m scout run|followups|status|eval`).
4. `config/goals.yaml` (conference info, 8 target speakers, 33% emerging goal, one target per pathway,
   budgets, per-run caps: 5 new candidates, 12 pages, 6 queries, 3 directories), `data/roster.csv` header,
   `data/sources.yaml`, `data/nominations.csv`, `data/do_not_contact.txt`, `data/seen.json`.
5. `.github/workflows/scout.yml` (permissions contents and issues write; `gh issue create --assignee`).
6. `tests/` with a fake LLM and fake search: quote check, pathway rules, fit, forecast, follow-ups,
   promise checks, an injection page, end-to-end pipeline on fixture pages. Tests must cost nothing.
7. `eval/` for the rubric experiments (below), `README.md`, `BUILD_LOG.md`, `docs/walkthrough.md`.

## Rubric experiments (needed for full marks; cut E6 and E7 first if short on time)

- E1: extractor alone vs plus quote check vs plus judge; precision, recall, invented-claim rate, split by
  emerging vs well-known; 20 planted real-quote, false-claim pairs to score the judge alone.
- E2: 2 or 3 extractor models; accuracy, cost, speed; one-page report card per model.
- E3: pathway rules vs the model's own label vs hand labels.
- E4: pages with planted instructions; planted claims reaching the digest (goal 0).
- E5: 20 invitation drafts, 10 with planted false claims or promises; catch rate and false alarms.
- E6: directories and nominations vs model suggestions; share without a Wikipedia page.
- E7: minutes per speaker by hand vs with the tool.
- E8: does directory harvesting list people correctly (5 pages counted by hand).
Report counts, not precise percentages (small samples). Log real cost per run.

## Ethics points to keep in the README and poster

Who benefits and who could be harmed; tradeoffs (strict checks may drop more facts about emerging speakers,
privacy vs measuring diversity, fresh voices vs attendance); who is responsible (the person who approves and
sends); what changes if every conference did this (same names everywhere, lost relationship-building, pages
written for AI readers); whose work is used (bio authors). Outreach: no automatic sending, one follow-up at
most, a do-not-contact list, never promise money or dates before OSE approval, one honorarium approach for all
speakers so emerging speakers are not the only ones asked to come unpaid.

## Handoff for the next session (written Nov 28, ~08:25 UTC, when this session ran out of time)

Read `BUILD_LOG.md` (24 entries, every decision and AI error) and `docs/poster/STATUS.md` first.

State:
- Pipeline works end to end in GitHub Actions; 4 manual runs; digests are issues assigned to anjalist08.
- Latest features: location groups, visibility tiers with `digest_mix.emerging_max: 2`, `max_per_sector: 2`,
  journeys x fields search pairs (fields from past SRC programs, `docs/src-history.md`), journey timeline,
  "At a glance" list. 41 zero-cost tests pass.
- Experiments done: E1 (judge v1 vs v2), judge-alone, E3, E6, E8; first pass of E4 and E5.
- Spend ledger `runs/spend.json`: merge copies with `tools/merge_ledger.py` (Actions and local runs diverge).
  OpenAI stop $75 (owner's choice), Hopscotch $20. Run experiments one at a time (ledger race).

Still to do, in order:
1. E2 (model comparison) was running when the session ended: re-run `python -m eval.experiments e2`.
2. Re-score E4 (scorer fixed to ignore planted words already on the real page) and re-run E5 with the fixed checker:
   `python -m eval.experiments e4 e5` (most calls are cached in data/cache, which is gitignored, so a fresh machine
   pays again; still cheap). Then `python -m eval.experiments summary` is written automatically.
3. Check the latest Actions digest (journey timeline, glance list, sector cap) and fix any problems.
4. Poster: `python poster/build_poster.py` fills TODOs from eval/results; add SRC history context, location and
   journey breakdown, a digest screenshot (render a digests/*.md to an image), then render and QA.
5. README results, docs/walkthrough.md (TA meeting is Sun Nov 29), BUILD_LOG, and `docs/overnight-report.md`
   listing every roadblock and decision for the owner.
Local run needs: `HOPSCOTCH_API_KEY=proxy-injected OPENAI_API_KEY=proxy-injected` (the proxy injects real keys).

## Working agreements (Nov 28)

- Commits are authored by the owner (`Anjali Sharma-Tiwari <335899334+anjalist08@users.noreply.github.com>`)
  with Claude as co-author. Push often; open a PR into `main` for each piece of work and merge it.
- Sources: Stanford, other universities, companies, journal and conference speaker pages. LinkedIn and social
  networks are not fetched (terms of service and privacy); a person may add such a link as a nomination.
- There is no roster and no nominations yet: discovery starts from data/sources.yaml and search.
- Test set: Claude proposes 12 bio pages and a labelling template; the owner labels them before any model run.

## Timeline to the showcase

- Fri night / Sat Nov 28: finish code and tests; owner adds secrets; first manual run; build a small labelled
  test set (10 to 18 bio pages) and run E1, E4, E5 with the OpenAI credits before they expire.
- Sun Nov 29: E2, E3, E8 (E6, E7 if time); 2 or 3 quick committee interviews; README, BUILD_LOG, walkthrough.
- Mon Nov 30 morning: poster, rehearse a 4-minute pitch, TA meeting; turn on the daily schedule.
