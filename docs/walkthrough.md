# Walkthrough: how SRC Speaker Scout works, file by file

Written for the pre-showcase TA meeting. Read it top to bottom once; then try explaining the pipeline aloud using
only the diagram and the "one line" summaries.

## The one-paragraph version

Every day at 3pm Pacific a GitHub Action runs `python -m scout run`. It finds bio pages of possible speakers
(from committee nominations, directory pages and web search aimed at the career paths the lineup is missing), reads
each page politely, has one model pull out facts **with exact quotes**, checks in plain code that every quote is
really on the page, has a second model from **another company** confirm each quote supports its claim, works out
the career path with fixed rules, scores how the person complements the current lineup, drafts a profile and an
invitation, checks the draft for invented facts and for promises of money, dates, rooms or travel, and posts
everything as a GitHub issue assigned to Anjali (GitHub emails it). **It never contacts a speaker.**

## The pipeline

```
 nominations.csv ─┐
 sources.yaml ────┼─► discover ─► fetch ─► extract ─► quote check ─► judge ─► career path ─► visibility ─► fit ─► writer ─► checker ─► digest ─► GitHub issue + email
 web search ──────┘   (code+LLM)  (code)   (Model A)    (code)      (Model B)   (rules)     (APIs+code)  (rules)  (Model A) (code+B)   (code)
                                                                    other vendor
```

Model A = Claude Haiku 5.5 (Anthropic). Model B = GPT-6 Luna (OpenAI). Both are called through Hopscotch, one
OpenAI-compatible API key that reaches models from many companies. Web search uses OpenAI's search tool until a
Tavily key is added.

## Files, in the order a run uses them

| File | One line | Model or code? |
|---|---|---|
| `scout/cli.py` | Commands `run`, `followups`, `status`; runs only 15:00 to 16:59 Los Angeles time, once a day | code |
| `scout/config.py` | Reads `config/goals.yaml` (targets, budgets, caps) and picks the search backend | code |
| `scout/llm.py` | The only door to any model: caching, cost log, budget stop **before** each call | code |
| `scout/discover.py` | Finds candidate pages; harvests directory pages; plans search queries from gaps | code + Model A |
| `scout/search.py` | Web search backends: Tavily, OpenAI web search, or none | API |
| `scout/fetch.py` | Downloads pages: robots.txt, clear user agent, delay, never social networks | code |
| `scout/extract.py` | Model A reads one page and returns claims, each with an exact quote and tags | Model A |
| `scout/verify.py` | Is the quote really on the page? Exact match after normalising, tiny fuzzy tolerance | code |
| `scout/judge.py` | Model B: does the real quote actually support the claim? supported / partial / unsupported | Model B |
| `scout/pathway.py` | Fixed rules turn checked facts into one of 8 career-path labels | code |
| `scout/enrich.py` | Wikipedia (famous?), Semantic Scholar citations, ORCID job timeline (only if it clearly matches) | APIs + code |
| `scout/fit.py` | Points for filling a gap, emerging speaker, new field or institution type; minus for overlap | code |
| `scout/roster.py` | Reads `data/roster.csv`; coverage, follow-ups due (7+ days), invitations still needed | code |
| `scout/writer.py` | Model A drafts profile and invitation; checker = code rules + Model B | Model A + B + code |
| `scout/pipeline.py` | Runs all of the above for each candidate; a budget stop or a bad page never crashes the run | code |
| `scout/digest.py` | Writes the markdown digest | code |
| `scout/notify.py` | Opens the GitHub issue assigned to Anjali; optional SMTP email | code |
| `.github/workflows/scout.yml` | Daily schedule plus a "Run workflow" button; runs tests first; commits results | config |

## The ideas a TA is most likely to ask about

**Why two models and a code check?** One model cannot reliably catch its own invented facts. The quote check is
plain code, so no page and no prompt can talk its way past it. But a real quote can still be misread ("joined" vs
"led", wrong year), so a model from a different company, trained differently, judges whether the quote supports
the claim. E1 measures what each layer adds.

**What stops a web page from hijacking the model?** Page text is labelled untrusted in every prompt, and anything
the extractor says must be backed by a quote the code finds on the page. A planted instruction can only get through
if its own text is quoted and the judge accepts it as a fact; E4 tests this with 4 kinds of planted instructions.

**Why rules for the career path instead of asking the model?** Rules can be read, explained and tested; E3 compares
them with simply asking the model.

**How is "emerging speaker" decided?** No Wikipedia article with that name and at most 2 talks on their page. It is
shown to the committee, used for the "a third emerging" goal, and never used to rank people's worth.

**How does it avoid famous names?** Search queries ask for kinds of pages (lecturers, postdocs, alumni spotlights,
community colleges) and phrases ("previously worked at", "returned to"), never for names. Directory harvesting only
keeps people whose names are on the page and whose links are real links on the page.

**What does it refuse to do?** Contact anyone; guess gender, race or identity; read LinkedIn or social networks;
promise money, dates, rooms or travel (flagged by the checker); suggest people on the do-not-contact list.

**How is money controlled?** `llm.py` estimates each call's worst case and refuses it if it could cross the stop
($75 OpenAI, $20 Hopscotch, plus daily stops). Prices are pessimistic. Every reply is cached, so re-running
experiments costs nothing. `python -m scout status` shows spend.

**What did the AI get wrong while building it?** See `BUILD_LOG.md`, entries marked [AI error]: a wrong model name,
cut-off replies from reasoning models that only a live run revealed, a page extractor that dropped names,
guessed URLs that did not exist, and a labelling guide that hinted at answers.

## Try it

```bash
python -m pytest -q                 # 32 tests, free, no network
python -m scout status              # spend and lineup coverage
python -m scout run --force --no-notify --pages 3   # a small real run (needs the API keys)
```
