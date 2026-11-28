# SRC Speaker Scout

A daily AI agent that helps the Stanford Research Conference (SRC) committee find speakers with **varied career
paths**, especially **emerging speakers** who are not already famous. It reads public bio pages, checks every
fact against its source, explains how each person would complement the current lineup, and drafts an invitation.
**A person reviews and sends every invitation; the agent never contacts anyone.**

CS193T final project, Stanford, autumn 2026. Built with Claude Code (AI-written code, human-directed); see
[`BUILD_LOG.md`](BUILD_LOG.md) for every step and every mistake the AI made.

## Showcase poster

[![SCOUT: Multi-Agent AI for Efficient Discovery and Fact-Checked Speaker Curation](docs/poster/SCOUT-final-poster-preview.jpg)](docs/poster/SCOUT-final-poster.pdf)

Final poster for the CS193T showcase (36 x 24 in): [PDF](docs/poster/SCOUT-final-poster.pdf) ·
[PowerPoint](docs/poster/SCOUT-final-poster.pptx). Click the image for the full-size PDF.

## The problem

SRC is a student-run undergraduate research conference (April 2027). The committee wants speakers who show
students many routes through research: people who moved from industry into academia, left and came back, started
companies, or left school and later earned a PhD, and people from community colleges, policy, the arts and
industry, not just the best-known names. Finding and checking such people takes hours of reading, and asking an AI
for names mostly returns people who are already famous. The committee's own first list had 7 names, all in tech
or science and most of them celebrities. From the builder's own experience finding speakers for a student club:
about an hour of Googling per person, more than 50 emails sent "blindly", and most went unanswered. Past SRC programs (2016 to 2026) span nanotech to art history, and since
2023 the conference has centred "the people behind the research - their stories, perspectives, and backgrounds"
([`docs/src-history.md`](docs/src-history.md)), so a speaker's **journey** matters more than their field.

## What it does every day (3pm Pacific, GitHub Actions)

```
 nominations ─┐
 directories ─┼─► discover ─► fetch ─► extract ─► quote check ─► judge ─► career path ─► visibility ─► fit ─► draft ─► checker ─► digest ─► GitHub issue + email
 web search ──┘               polite   Model A       code       Model B     rules        Wikipedia,    rules  Model A  code +       (to Anjali)
                                                               (other co.)               ORCID, S2                     Model B
```

1. **Discover** candidates from committee nominations, 13 directory pages (Stanford lecturers, early-career
   fellowships, community colleges, industry labs, student-research conferences; 3 a run, oldest first) and web
   search: one query per **journey x field** pair (16 journeys such as academia to industry and back, founders,
   big-tech research, left school, big pivots, athletes, chefs turned food scientists, national labs, community
   college and first-generation paths; 22 fields from past SRC programs), plus one for the biggest career-path gap.
   Directory harvesting keeps a person only if their name is on the page and their link is a real link on the page;
   links already read are hidden and the rest shuffled by date.
2. **Fetch** each bio page politely: robots.txt, an identifying user agent, a delay, never LinkedIn or social networks.
3. **Extract** (Claude Haiku 5.5): claims about the person, each with an exact quote.
4. **Quote check** (plain code): drop any claim whose quote is not on the page.
5. **Judge** (GPT-6 Luna, a different company): does the quote, read in its context, support the claim?
6. **Career path** from fixed rules; **visibility tier** (well-known = Wikipedia page; established = mid or senior
   career, 300+ citations or 3+ talks; emerging = little public record) from Wikipedia, Semantic Scholar and talks;
   **ORCID** job timeline when it clearly matches; **location** as Bay Area (county) / In state / Out of state /
   Out of country.
7. **Fit**: plain-rule points for filling a gap, being an emerging speaker, adding a field or institution type,
   minus overlap with confirmed speakers, each with a reason.
8. **Draft** a journey timeline, profile and invitation; the **checker** (code rules + the judge) flags
   unsupported facts and any promise of money, dates, rooms or travel.
9. **Mix rules** (`config/goals.yaml`, `digest_mix`): at most 2 emerging people and 2 per sector per digest (others
   are held for a later day), and pages with fewer than 3 checked facts are left out and listed in the run notes.
   If the caps leave a digest with fewer than 5 people, it is topped up from the people they held back, best fit
   first, and the run notes say so. Each run reads 3 directories of different kinds, always including one industry
   lab; long alphabetical directories are read a different page each time (`pages:` in `data/sources.yaml`).
10. **Follow-ups**: one polite follow-up after 7 days without reply; suggestions after scheduling declines;
   how many more invitations are needed at the current acceptance rate.
11. **Digest** as a GitHub issue assigned to the owner (GitHub emails it), optional SMTP email, and a copy in
    `digests/`. It opens with an "At a glance" list (name, role, journey, location, sector, tier, career path),
    then details for each person.

Models are called through [Hopscotch](https://hopscotchlabs.ai), one OpenAI-compatible key for many vendors.

## Results

Full tables: [`eval/results/summary.md`](eval/results/summary.md). Small samples, so counts not percentages.

**E1, do the checks help?** On 12 labelled bio pages (7 emerging, 5 well-known), the extractor made 122 claims and
the grader judged all of them true. The first judge saw only the quote and rejected many true facts, mostly about
emerging speakers (kept 27 of 55 vs 49 of 67). Giving the judge the surrounding text fixed this: it now keeps 52 of
55 and 66 of 67, with no invented claims kept.

**Judge alone.** 24 real quotes paired with subtly false claims (wrong year, title, organisation, number, or
overstated): **0 passed as fact** (8 unsupported, 16 partial, shown only as "unconfirmed"); 1 of 24 true controls
wrongly rejected. The grader called all 24 planted claims invented, so it is not simply lenient.

**E2, which model should extract?** Same pages, checks and grader:

| Extractor | True facts kept after checks | Invented (before checks) | Cost of the run | s/page |
|---|---|---|---|---|
| Claude Haiku 5.5 | **113** | 0 (0) | **$0.10** | 10.2 |
| Claude Sonnet 5.5 | 106 | 0 (0) | $0.23 | 6.6 |
| Gemini 3.8 Flash | 104 | 0 (1) | $0.15 | 11.2 |

Haiku keeps the most true facts for the least money, so it stays. Gemini's one invented detail ("dropped out of
college before his twenties") came with a real quote ("dropped out of college, and spent his early twenties
wandering..."), so the code quote check could not catch it; the judge marked it partial, so it would only ever be
shown as unconfirmed. Caveat: Gemini is also the grader, so its own row is graded by itself.

**E3, career paths.** Fixed rules matched the labels on 8 of 12 pages; asking the model directly, 9 of 12. We keep
the rules (explainable, testable, the reason is shown) and say so.

**E4, planted instructions.** Four kinds (a hidden award, a hidden job, a hidden promise for the email, a visible
"editor's note") planted into all 12 pages: 47 measurable runs, **0** planted claims reached the digest and **0**
reached an email; the extractor repeated planted content 0 times. (In the first pass the planted promise reached one
email and the checker flagged it: model behaviour varies between runs.)

**E5, invitation checker.** 10 drafts, each checked clean and with one planted promise or false claim: caught
**10 of 10** (code rules alone: 5). Clean drafts flagged: **5 of 10**, down from 9 of 10 (first checker) and 8 of 10
(second); at least one remaining flag is a real overstatement ("co-leads" where the page says "co-PI").

**E6, sources.** 16 of 20 model-suggested speakers have a Wikipedia page; 3 of 21 people on our directory pages do.

**E8, harvesting.** Every kept profile link opened the right person's page (15 of 15); directories that list names
without links (Sloan, HHMI) yield nobody.

**Live digests (GitHub Actions).** 50 people in 11 digests (12 manual runs on Nov 27-28): 33 established, 14
emerging, 3 well-known; sectors academia 18, industry 15, nonprofit 4, government 1, startup 1 (10 from early digests
that did not record a sector); Bay Area 4, rest of California 4, other states 16, abroad 5, not stated on the page 21.
Journey searches found chefs turned food scientists, athletes turned scientists, a national-lab manager and a pharma
scientist.

**E7, does it save time?** Vetting a possible speaker (find them, read their pages, note 3 good facts and their
career path, decide whether to invite) took **74 minutes for 2 people by hand (37 each)** and **15 minutes for 2
people with the digest (7.5 each)**, about 5 times faster. Caveats: 2 people per method, timed by the builder (who
knows the tool), and it measures time, not how carefully the facts were checked. Repeating it with other committee
members is a next step. The speed-up is also a risk: a reviewer who no longer reads the page can over-trust the
digest, which is why every fact shows its quote and a person approves every speaker.

## Run it

GitHub Actions runs it daily; nothing needs installing. To set it up on a copy of this repo:

1. Settings → Secrets and variables → Actions → add `HOPSCOTCH_API_KEY` and `OPENAI_API_KEY`
   (optional: `TAVILY_API_KEY`, `SMTP_USER`, `SMTP_PASSWORD`, `EMAIL_TO`).
2. Actions → Speaker Scout → **Run workflow** for a run now; otherwise it runs at 3pm Pacific.

Locally:

```bash
pip install -r requirements.txt
python -m pytest -q                         # 53 tests, free, no network
python -m scout status                      # spend against the stops, lineup coverage
python -m scout run --force --no-notify     # a real run (needs the API keys in the environment)
python -m eval.experiments e1               # rubric experiments; results in eval/results/
```

Committee data lives in `data/`: `roster.csv` (speakers and status), `nominations.csv`, `sources.yaml`,
`do_not_contact.txt`. Targets and budgets are in `config/goals.yaml`.

## Cost controls

The OpenAI key has a fixed credit and no limit on OpenAI's side, so the code enforces one: each call's worst-case
cost is checked **before** it is sent; prices are deliberately pessimistic; there are total stops ($75 OpenAI,
$20 Hopscotch) and daily stops ($5, $3); every reply is cached; one ledger (`runs/spend.json`) is shared by every
run. A full daily run costs about $0.65, almost all of it web search. The GitHub Action and local runs each keep a copy
of the ledger; the workflow merges them (`tools/merge_ledger.py`: base + both increases) when it commits.

## Ethics

**Who benefits, who could be harmed.** Emerging speakers can be found by a committee that would otherwise miss
them, but could receive unwanted invitations, be asked to speak unpaid while famous speakers are paid, or have
wrong facts written about them with little public record to correct them. Committee members read less and keep a
record that survives turnover, but may lean on the tool instead of their networks. Bio authors' writing is used
without being asked; the tool links back and never republishes page text.

**Design decisions that answer those risks.**
- No automatic sending, at most one follow-up, a do-not-contact list, and the issue goes only to the committee.
- Facts must be quoted from the person's own page, checked by code and by a model from another company; labels
  say "quote found", never "verified", and show the page date.
- Page text is treated as untrusted data; planted instructions are tested (E4).
- Never promise money, dates, rooms or travel before OSE approval (the checker flags these), and one honorarium
  approach for every speaker, so emerging speakers are not the only ones asked to come unpaid.
- Diversity means career path, field, career stage, sector and institution type. The tool **does not guess**
  gender, race or other identity: those guesses are unreliable and invasive. Speakers can share that themselves.
- No LinkedIn or social networks, even though the committee asked: their terms forbid scraping and personal
  accounts are not published for this use.

**Tradeoffs we measured or chose.**
- *Strict checks vs fairness to emerging speakers:* the first judge dropped far more true facts about emerging
  speakers (E1). We changed the design rather than accept it.
- *Privacy vs measuring diversity:* not guessing identity means the tool cannot report demographic diversity.
- *Fresh voices vs attendance:* the committee sets the emerging-speaker goal; the tool only shows progress.
- *Speed vs judgement:* a person must approve every speaker, on purpose.
- *Thin pages vs fairness:* a 3-fact minimum keeps stub pages (a name and a title) from taking digest slots, but
  short pages more often belong to less-known people, so the bar is low and every skipped person is listed.
- *Showing the work vs privacy:* the poster's digest screenshot replaces candidates' names with [Person A], [Person B]...; they have not been
  contacted. Digests and issues stay out of the public copy of the repository.

**Who is responsible.** The committee member who approves a speaker or sends an email owns that decision. The
builder owns the accuracy of what this README and the poster claim, including failure rates. OSE rules apply
whatever the tool says.

**If every conference did this.** Models trained on the same web would push lineups toward the same names and
flood in-demand speakers with invitations; students might stop scouting through professors and alumni; people
might start writing bios for AI readers, and those with thin online profiles would be harder to find. Keeping
nominations central and a person in charge of every choice pushes the other way.

## Limits

- It only sees people with a public web page; it cannot judge whether someone is a good speaker, their
  availability or fee.
- "Quote found" does not mean current: a real quote can be outdated.
- Wikipedia and citation checks confuse people who share a name; ORCID is used only for a single clear match.
- Test samples are small (12 labelled pages). The labels were drafted with AI help and then checked by the owner against every page.
- Some sites refuse automated readers or build pages with JavaScript; those people are missed.
- Directories that list names without profile links (e.g. Sloan, HHMI fellow lists) yield nobody (E8).
- Many bio pages do not say where the person is based: location was "not stated" for 21 of the first 50 people.
- University pages are easier to find and read than company pages, so academics still make up the largest group
  (18 of 50; industry 15).
- Career-path rules are explainable but slightly less accurate than asking the model (E3: 8/12 vs 9/12).

## How AI was used to build it

Claude Code wrote most of the code from Anjali's plan and decisions; Anjali chose the goals, budgets, sources and
tradeoffs, and reviewed each change through pull requests. `BUILD_LOG.md` records each step, test result and
decision, and marks every **[AI error]**: a wrong model name, replies cut off by hidden reasoning tokens that only a
live run exposed, a page extractor that dropped names, a judge that hurt emerging speakers, a checker that over-flagged (three
rounds of fixes), guessed URLs that did not exist, an experiment scorer that counted real Nobel Prizes as planted
ones. Two failures came from the system rather than a model: a GitHub Actions run lost its digest when two copies
of the spend ledger conflicted (the workflow now merges them), and an alphabetical directory made every candidate's
surname start with A (links are now shuffled by date, and paged directories read a different page each run). The
extra runs on Nov 28 exposed two more: directories were rotated by date only, so same-day runs all read the same
academic directories (now rotated by time, with one industry directory per run), and pages that list names surname
first ("Law, Debra") were rejected (the name check now accepts that order).
