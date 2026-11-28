# SRC Speaker Scout: handoff for Claude Code

Read this first, then `BUILD_LOG.md` (every action, test result, decision and AI error, in order) and
`docs/poster/STATUS.md`. Last updated **Sat Nov 28, 2026, ~08:30 UTC** at the end of the first build session, which
ran out of time. Everything below is current; where it differs from older notes, this file wins.

---

## 1. Who and what

- **Owner:** Anjali Sharma-Tiwari (GitHub `anjalist08`; use as issue assignee), a member of the Stanford Research
  Conference (SRC) committee, run by the Stanford Undergraduate Research Association (SURA). SRC is in **April 2027**.
- **Also the owner's CS193T final project.** Deadlines: **TA meeting Sun Nov 29, 2026** (reviews the
  implementation; owner must be able to explain every part: `docs/walkthrough.md`), **showcase poster session Mon Nov
  30, 2026, 4pm PT** (poster + 3 to 5 minute talk + live demo of the latest GitHub digest issue).
- Grading: `docs/course/final-project-rubric.pdf` (Technical, Ethics, Context, 1 to 4 each; aim for 4 in all).
  Instructor guidance and ethics questions: `docs/course/final-project-early-advice.txt`.
- The course encourages vibe coding. Claude writes most code; the owner directs and decides.
- Project plan (claude.ai doc, older, laptop-based; superseded where it conflicts): https://claude.ai/artifact/19Jcnf12bFdCResKbcojsD
  (`docs/project-plan.md` was never exported; read the doc with the Claude Docs tools if needed.)
- Committee planner page (claude.ai, reference only): https://claude.ai/artifact/19Tj8TpTro2dEdo2x3aQjY
- Repo: https://github.com/anjalist08/src-speaker-scout (private until after the showcase; later publish a public
  copy without `data/`, `digests/` and issues).
- **Tavily search comes later** (in a couple of months); until then OpenAI web search is used.

## 2. Working agreements (owner's standing instructions)

- **Authorship:** every commit authored by `Anjali Sharma-Tiwari <335899334+anjalist08@users.noreply.github.com>`
  (set with `git config user.name/user.email`), ending with the Claude co-author trailer the system reminder gives.
- **Push often; open a PR into `main` for every piece of work and merge it yourself.** Develop on the branch the
  session names (first session: `claude/eloquent-gates-r3bx7i`).
- **Log everything in `BUILD_LOG.md`**: what was asked, what was done, tests run and results, decisions and why,
  roadblocks, next steps. Mark AI mistakes **[AI error]** (they go on the poster). Update it with each commit.
- **When the owner is away:** keep working, make a decision at each roadblock, log it, and write
  `docs/overnight-report.md` listing every roadblock and decision for the morning report.
- **Never** put an API key in code, chat, commits or logs. Never contact speakers.
- Sources: Stanford, universities, companies, institutes, journals and conference speaker pages. **No LinkedIn or
  social networks** (owner asked; declined for terms-of-service and privacy reasons, she accepted). A person may add
  such a link as a nomination; it is shown, never fetched.
- No identity guessing (gender, race). Diversity = career path, field, stage, sector, institution type, location.

## 3. What the agent does (implemented and working)

Every day a GitHub Action (`.github/workflows/scout.yml`, cron `7 22,23 * * *` UTC; code runs only between 15:00 and
16:59 Los Angeles time and once per day; manual "Run workflow" button with `force` for demos) runs
`python -m scout run`:

1. **Discover** (`scout/discover.py`): nominations (`data/nominations.csv`, empty so far), 3 directories per run
   from `data/sources.yaml` (oldest first; names must be on the page and links real), and web search: one query
   per **journey x field** pair plus one for the biggest career-path gap.
2. **Fetch** (`scout/fetch.py`): robots.txt, identifying user agent with the repo URL, delay, no social networks;
   keeps page title and h1 (names live there).
3. **Extract** (Claude Haiku 5.5): claims with exact quotes, tags, career stage, institution type, **location**.
4. **Quote check** (`scout/verify.py`, code). 5. **Judge v2** (GPT-6 Luna, other vendor) sees each quote **with
   ~300 chars of page context** and the title. 6. **Career path** (`scout/pathway.py`, rules).
7. **Visibility** (`scout/enrich.py`): Wikipedia (with retries), Semantic Scholar citations, ORCID timeline
   (single page-consistent match only) -> tier **well-known / established / emerging**.
8. **Location** (`scout/geo.py`): Bay Area (county) / In state (county) / Out of state (state) / Out of country.
9. **Fit** (`scout/fit.py`, rules with reasons). 10. **Draft** (writer): **journey timeline**, what they do, why
    they fit, fit with lineup, invitation email. 11. **Checker**: code promise rules + judge, told the committee's
    own conference details (April 2027, formats) are allowed.
12. **Digest** (`scout/digest.py`): "At a glance" list (name, role, journey, location, sector, tier, path) then
    details; follow-ups; forecast; run notes with cost. **GitHub issue assigned to anjalist08** (GitHub emails her)
    plus optional SMTP email (`scout/notify.py`). Commits `digests/`, `data/seen.json`, `runs/`.
- **Digest mix** (`config/goals.yaml` `digest_mix`): `emerging_max: 2` (owner wants mostly people with some
  background, only 1 to 2 really lesser-known), `max_per_sector: 2`. People over a cap are held for a later digest
  (not marked seen).
- **Journeys and fields** (`config/goals.yaml`): 16 journeys (academia to industry and back, founders and founding
  engineers, big-tech research and leadership, left school, big pivots, athletes/Olympians, chefs turned food
  scientists, government and national labs, drug discovery, arts/military/trades first careers, community college
  and first-gen, lab to policy, physician-scientists) x 22 fields taken from past SRC programs (`docs/src-history.md`).
  Owner: **the journey matters more than the field**.
- Per-run caps: 5 candidates, 18 pages, 7 searches, 3 directories (about $0.70 OpenAI + $0.02 Hopscotch a run).

## 4. Models, keys, budget, environment

- Models via **Hopscotch** (OpenAI-compatible, `https://api.hopscotchlabs.ai/v1`): extractor/writer/planner
  `anthropic/claude-haiku-5-5`; judge **`openai-main/gpt-6-luna`** (`openai/gpt-6-luna` is rejected); test grader
  `google-aistudio/gemini-3.8-flash`; E2 comparison also `anthropic/claude-sonnet-5-5`. No Opus or Fable.
  Reasoning models spend hidden tokens: keep max_tokens generous; cut-off replies are never cached.
- Search: OpenAI Responses `web_search` with `gpt-6-luna` on the owner's OpenAI key (Tavily when its key exists).
- **Budget stops (`config/goals.yaml`):** OpenAI **$75 total** (owner's final choice; credit $100, no limit on
  OpenAI's side, auto-recharge off) and $5/day; Hopscotch $20 (key limit $25) and $3/day. `scout/llm.py` checks
  each call's worst-case cost **before** sending, prices pessimistically, bills reasoning tokens, retries 5xx.
  Kill switch `SCOUT_DISABLE_OPENAI=1`. Spend so far (end of session 1): **Hopscotch $0.72, OpenAI $2.45**.
- **Ledger `runs/spend.json`** is committed and shared. Actions runs and local runs each update their own copy;
  merge with `python tools/merge_ledger.py base.json theirs.json mine.json > runs/spend.json`. Run experiments one
  at a time (two processes writing the ledger can lose an entry).
- **GitHub secrets set by owner:** `HOPSCOTCH_API_KEY`, `OPENAI_API_KEY` (keys are `.strip()`ped: the first secret
  had a trailing newline). Optional: `TAVILY_API_KEY`, `SMTP_*`, `EMAIL_TO`. The Monday demo may use a new OpenAI key
  (update the secret; ledger then counts against the same stop unless `already_spent` is adjusted).
- **Cloud environment `src-speaker-scout`:** network set to full access by the owner (bio pages live on any host).
  Keys are injected by the proxy for `api.hopscotchlabs.ai` and `api.openai.com`; for local runs set placeholders:
  `HOPSCOTCH_API_KEY=proxy-injected OPENAI_API_KEY=proxy-injected python -m scout run --force --no-notify`.
  (A stale secret for `api.hoppscotch.io`, a typo of the owner's, is unused.) `data/cache/` is gitignored, so a new
  machine re-pays for cached calls (cheap).

## 5. Status at handoff

- **Live:** 4 manual Actions runs (issues #15 and later), the owner received the emails and gave feedback that is
  all implemented (location, mix, breadth, journeys, glance list). The daily schedule is on.
- **Tests:** 41 zero-cost tests (`python -m pytest -q`), run before every daily run.
- **Experiments** (`eval/experiments.py`, results in `eval/results/`, summary in `eval/results/summary.md`):
  - E1 (12 labelled pages, labels AI-drafted then **checked by the owner**): 122 claims, 0 invented. Judge v1
    (quote only) kept 27/55 true facts for emerging vs 49/67 well-known; **judge v2 (context) 52/55 and 66/67**.
  - Judge alone (v2): 24 planted false claims, **0 passed as fact** (8 unsupported, 16 partial); 1/24 false alarm.
    Grader sanity check: Gemini called all 24 invented.
  - E3 career paths: rules 6/12 on v1 facts, **8/12 on v2**, model alone **9/12**.
  - E6: model-suggested speakers 16/20 have Wikipedia pages vs **3/21** people from our directories.
  - E8: harvested links opened the right person's page 15/15 (The Conversation, Stanford English, Bioengineering);
    Sloan and HHMI listed 0 (names not linked).
  - E4 (first pass, scorer bug since fixed): planted promise reached 1 email and was flagged. Needs re-score.
  - E5 (first pass, old checker): caught 10/10 planted errors but 9/10 false alarms (the April 2027 bug, since fixed).
  - E2: interrupted; not done. E7 (timing with a person): not done, likely "next steps".
- **Poster:** `docs/poster/src-speaker-scout-poster.pptx`, built by `python poster/build_poster.py` from Template A
  and `eval/results/*.json`; orange TODO boxes for missing results. Preview `docs/poster/poster-preview.jpg`;
  status and checklist `docs/poster/STATUS.md`. Templates and the CS152 example in `docs/poster/`.
- **Docs:** `README.md` (problem, pipeline, results so far, setup, cost controls, ethics tied to design, limits, AI
  use), `docs/walkthrough.md` (TA meeting), `docs/labelling-guide.md`, `docs/src-history.md`.

## 6. To do next, in order

1. `python -m eval.experiments e2` (model comparison: Haiku 5.5 vs Sonnet 5.5 vs Gemini 3.8 Flash).
2. `python -m eval.experiments e4 e5` (re-score E4 with the fixed scorer; re-run E5 with the fixed checker).
3. Check the latest Actions digest (journey timeline, glance list, sector cap); trigger a run if useful
   (`actions_run_trigger`, workflow `scout.yml`, inputs `{"force": true}`); fix problems; merge the ledger.
4. Poster: rebuild from results; add SRC history context, a location and journey breakdown, and a digest screenshot
   (render a `digests/*.md` with GitHub-like CSS and screenshot it with Playwright); render, QA, export a PDF.
5. README results section, walkthrough (new features: tiers, location, journeys, caps), BUILD_LOG, and
   `docs/overnight-report.md` (every roadblock and decision since the owner went to sleep).
6. Owner-only items to remind her of: committee quotes for the poster, choice of digest screenshot, E7 timing test,
   rehearse the 4-minute pitch.

## 7. Roadblocks hit so far (details in BUILD_LOG.md)

Hopscotch key saved under a typo host; GitHub App access missing at first; judge model slug wrong; network
allowlist blocked bio pages (owner set full access); reasoning-model replies cut off and cached; trafilatura dropped
names; Wikipedia 429s (needed a contact user agent); checker over-flagging (twice); judge v1 hurting emerging
speakers; Actions secret with a trailing newline; Hopscotch 503 outage; E4 scorer counting true facts; session
time limit. Each has a fix in the log.

## 8. Ethics points for README, poster and talk

Who benefits and who could be harmed (emerging speakers, committee, students, bio authors, OSE); tradeoffs (strict
checks vs fairness to emerging speakers, measured in E1 and fixed; privacy vs measuring diversity; fresh voices vs
attendance; speed vs judgement); who is responsible (the person who approves and sends; the builder for claims);
if every conference did this (same names, lost relationship-building, bios written for AI); whose work is used
(bio authors; link back, never republish). Outreach rules: no automatic sending, one follow-up at most, a
do-not-contact list, never promise money or dates before OSE approval, one honorarium approach for all speakers.
