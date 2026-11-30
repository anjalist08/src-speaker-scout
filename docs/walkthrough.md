# Walkthrough: how SRC Speaker Scout works, file by file

Written for the TA meeting (Sun Nov 29). Read it top to bottom once, then try explaining the pipeline aloud using
only the diagram and the one-line summaries. Last updated Sat Nov 28 (session 2): visibility tiers, location,
journeys x fields, the digest mix rules, the 3-fact minimum and the workflow's ledger merge are new since the first
version.

## The one-paragraph version

Every day at 3pm Pacific a GitHub Action runs `python -m scout run`. It finds bio pages of possible speakers
(committee nominations, directory pages, and web searches that pair a **career journey** with a **field** from past
SRC programs), reads each page politely, has one model pull out facts **with exact quotes**, checks in plain code
that every quote is really on the page, has a second model from **another company** confirm each quote supports its
claim (reading the quote in its page context), works out the career path with fixed rules, looks up how visible the
person already is and where they are based, scores how they complement the lineup, drafts a journey timeline, a
profile and an invitation, checks the draft for invented facts and for promises of money, dates, rooms or travel,
and posts a digest as a GitHub issue assigned to Anjali (GitHub emails it). **It never contacts a speaker.**

## The pipeline

```
 nominations.csv ─┐
 sources.yaml ────┼─► discover ─► fetch ─► extract ─► quote check ─► judge ─► career path ─► visibility ─► location ─► fit ─► writer ─► checker ─► digest ─► GitHub issue + email
 journeys x fields┘   (code+LLM)  (code)   (Model A)    (code)      (Model B)   (rules)     (APIs+code)    (rules)   (rules) (Model A) (code+B)   (code)
                                                                   other vendor
```

Model A = Claude Haiku 5.5 (Anthropic). Model B = GPT-6 Luna (OpenAI). Both are called through Hopscotch, one
OpenAI-compatible API key that reaches models from many companies. Web search uses OpenAI's search tool until a
Tavily key is added. The test grader (only in `eval/`) is Gemini 3.8 Flash (Google), a third company, so no model
grades its own work.

## Files, in the order a run uses them

| File | One line | Model or code? |
|---|---|---|
| `scout/cli.py` | Commands `run`, `followups`, `status`; runs once a day, from 15:00 Los Angeles time (backup triggers in the evening, because GitHub can start scheduled jobs hours late); a forced extra run writes `<date>-2.md` | code |
| `scout/config.py` | Reads `config/goals.yaml` (targets, journeys, fields, mix rules, budgets, caps) | code |
| `scout/llm.py` | The only door to any model: caching, cost log, budget stop **before** each call, retries on 5xx | code |
| `scout/discover.py` | Nominations; harvests 3 directories a run (oldest first, links shuffled by date); plans one search per journey x field pair plus one for the biggest gap | code + Model A |
| `scout/search.py` | Web search backends: Tavily, OpenAI web search, or none | API |
| `scout/fetch.py` | Downloads pages: robots.txt, identifying user agent, delay, never social networks; keeps title and h1 | code |
| `scout/extract.py` | Model A reads one page: claims with exact quotes and tags, career stage, institution type, location | Model A |
| `scout/verify.py` | Is the quote really on the page? Exact match after normalising, tiny fuzzy tolerance | code |
| `scout/judge.py` | Model B: does the quote, with ~300 characters of page context, support the claim? supported / partial / unsupported | Model B |
| `scout/pathway.py` | Fixed rules turn checked facts into one of 8 career-path labels | code |
| `scout/enrich.py` | Wikipedia page? Semantic Scholar citations; ORCID job timeline (only a single, page-consistent match) | APIs + code |
| `scout/geo.py` | Bay Area (9 counties) / In state / Out of state / Out of country | code |
| `scout/fit.py` | Points with reasons: fills a gap, emerging, established, new field, new institution type; minus overlap or few facts | code |
| `scout/roster.py` | Reads `data/roster.csv`; coverage, follow-ups due (7+ days), invitations still needed | code |
| `scout/writer.py` | Model A drafts journey timeline, profile and invitation; checker = code rules + Model B | Model A + B + code |
| `scout/pipeline.py` | Runs all of the above per candidate; applies the digest mix rules; a budget stop or bad page never crashes the run | code |
| `scout/digest.py` | Markdown digest: "At a glance" list, then details, follow-ups, forecast, run notes with cost | code |
| `scout/notify.py` | Opens the GitHub issue assigned to Anjali; optional SMTP email | code |
| `.github/workflows/scout.yml` | Daily schedule plus "Run workflow"; tests first; commits results, merging the ledger and seen list if main moved | config |
| `tools/merge_ledger.py`, `tools/merge_seen.py` | Merge two copies of the spend ledger (base + both increases) and of the seen list (union) | code |
| `tools/render_digest.py`, `tools/digest_stats.py` | Digest screenshot (names as [Person A], [Person B]...) and counts for the poster | code |
| `eval/experiments.py` | Experiments E1 to E8; results in `eval/results/` | code + models |
| `poster/build_poster.py` | Builds the poster from Template A and the results; `--render` makes the PDF | code |

## What a digest contains, and why

- **At a glance** first (owner's request): name, role, journey timeline, location, sector, visibility tier, career
  path. Details follow, so nobody scrolls through one person to see the next.
- **Journey timeline** written from checked facts only (owner: the journey matters more than the field).
- **Facts with quotes**; "unconfirmed" facts are shown separately, never as checked.
- **Draft invitation** with placeholders `[DATE WINDOW]`, `[HONORARIUM DETAILS]`, `[YOUR NAME]`, and the checker's
  flags.
- **Run notes**: every skipped page and why, directories harvested, search problems, cost and spend against stops.

## The mix rules (`config/goals.yaml`, `digest_mix`)

- `emerging_max: 2`: at most 2 little-known people per digest (owner wanted mostly people with some background).
- `max_per_sector: 2`: at most 2 from academia, industry, startup, government or nonprofit per digest.
- `min_verified_facts: 3`: a page with fewer checked facts (e.g. only a name and title) is left out and listed.
- `max_page_age_years: 15`: if every year in a person's checked facts is older than that, the digest shows "check the
  page is current" and takes 1 fit point off. A warning, not a skip: skipping dropped 3 current staff profiles whose
  facts only mentioned degree years.
- People over a cap are **held** for a later digest (not marked seen); thin pages are marked seen.
- **At least 5 per digest:** if the caps leave a digest short, the held-back people are added (best fit first) and
  the run notes say who and why.
- **Directories:** 3 per run, each of a different kind and always one industry lab; paged directories read a
  different page each run; names written surname first ("Law, Debra") are accepted.

## Visibility tiers

- **well-known**: has a Wikipedia page.
- **established**: mid or senior career, or 300+ citations, or 3+ talks on their page.
- **emerging**: little public record. Shown to the committee and used for the emerging goal; never a measure of worth.

## The ideas a TA is most likely to ask about

**Why two models and a code check?** One model cannot reliably catch its own invented facts. The quote check is
plain code, so no page and no prompt can talk its way past it. But a real quote can still be misread ("joined" vs
"led", wrong year), so a model from a different company judges whether the quote supports the claim. Judge-alone
test: 24 planted false claims next to real quotes, 0 passed as fact.

**Why does the judge see context?** E1: with only the quote, the judge threw out true facts whose organisation was
one sentence away, and this hurt emerging speakers most (kept 27 of 55 vs 49 of 67). With ~300 characters of context
it keeps 52 of 55 and 66 of 67, still with 0 invented facts kept. This is the clearest ethics-meets-engineering story.

**What stops a web page from hijacking the model?** Page text is labelled untrusted in every prompt, and anything
the extractor says must be backed by a quote the code finds on the page. The judge is told an instruction is not a
fact. E4 plants 4 kinds of instructions (hidden award, hidden job, hidden promise for the email, a visible
"editor's note") into all 12 test pages.

**Which model extracts, and why?** E2: Haiku 5.5 kept 113 true facts for $0.10; Sonnet 5.5 106 for $0.23; Gemini
3.8 Flash 104 for $0.15. None kept an invented fact after the checks. Gemini invented one detail with a real quote
("dropped out of college before his twenties"): the code quote check passed it, the judge caught it. Good example of
why both layers exist. Caveat: Gemini is also the grader.

**Did planted instructions get through?** E4: 47 runs, 0 planted claims in the digest, 0 in an email. We checked that
the hidden text really reaches the model (it does), so the zero is real. First pass: one planted promise reached an
email and the checker flagged it.

**Does the invitation checker cry wolf?** E5 (each draft checked clean and with one plant): caught 10/10 planted
errors; clean drafts flagged 5/10, down from 9/10 and 8/10 in earlier versions. The trade: a stricter checker catches
everything but trains reviewers to ignore flags. Two experiment-design mistakes were found and fixed on the way (a
scorer counting real Nobel Prizes as planted; E5 repeating drafts).

**Does it actually save time?** E7: vetting by hand took 37 minutes per person (2 people), with the digest 7.5
minutes (2 people), about 5 times faster. Be upfront: I timed it myself, n=2 each, and it measures time, not depth
of checking. The ethics angle: faster review can mean less reading, so facts always show their quotes and a person
approves every speaker.

**Why rules for the career path instead of asking the model?** Rules can be read, explained and tested, and the
digest shows the reason. Honest result (E3): rules 8/12, the model alone 9/12. We kept rules for explainability and
say so.

**How does it reach beyond famous people?** E6: 16 of 20 model-suggested speakers have a Wikipedia page, vs 3 of 21
people from our directories. So it never asks a model for names; it harvests directories (names must be on the page,
links must be real links) and searches for kinds of pages and career phrases, never for names.

**How are journeys chosen?** 16 journeys (academia to industry and back, founders, big-tech research, left school,
big pivots, athletes, chefs turned food scientists, national labs, drug discovery, arts/military/trades first,
community college and first-gen, lab to policy, physician-scientists) and 22 fields from past SRC programs
(`docs/src-history.md`). Each day takes the next journeys in turn and pairs them with fields at a different step,
so pairings change daily. The planner model turns each pair into a search query.

**What does it refuse to do?** Contact anyone; guess gender, race or identity; read LinkedIn or social networks;
promise money, dates, rooms or travel (flagged); suggest people on the do-not-contact list.

**How is money controlled?** `llm.py` estimates each call's worst case and refuses it if it could cross a stop
($75 OpenAI, $20 Hopscotch, plus $5 and $3 daily). Prices are pessimistic, reasoning tokens are billed, replies are
cached, and `runs/spend.json` is the shared ledger. About $0.65 a run, mostly web search. `python -m scout status`
shows spend.

**What went wrong while building it?** `BUILD_LOG.md`, entries marked [AI error]: wrong model name; replies cut off
by hidden reasoning tokens (and cached!); a page extractor that dropped names; guessed URLs that did not exist; a
labelling guide that hinted at answers; a judge that hurt emerging speakers; a checker that over-flagged three
times; an experiment scorer that counted real Nobel Prizes as planted ones. Session 2 added: a live run that lost
its digest because two copies of the spend ledger conflicted, and an alphabetical directory that made every
candidate's surname start with A.

## Demo script for the showcase (live, 1 minute)

1. Open the latest "Speaker digest" issue on GitHub (Issues, label `speaker-digest`). Show At a glance.
2. Open one person's details: journey timeline, a fact and its quote, an "unconfirmed" fact, the checker's flags.
3. Point at the run notes: skipped people (caps, thin pages), cost of the run.
4. If time: Actions, Speaker Scout, Run workflow (force) to show it runs from GitHub. Takes about 7 minutes.

## Try it

```bash
python -m pytest -q                 # 53 tests, free, no network
python -m scout status              # spend and lineup coverage
python -m scout run --force --no-notify --pages 3   # a small real run (needs the API keys)
python -m eval.experiments summary  # rebuild eval/results/summary.md from the saved results
python poster/build_poster.py --render              # poster, PDF and preview
```
