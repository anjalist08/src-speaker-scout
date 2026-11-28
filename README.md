# SRC Speaker Scout

A daily AI agent that helps the Stanford Research Conference (SRC) committee find speakers with **varied career
paths**, especially **emerging speakers** who are not already famous. It reads public bio pages, checks every
fact against its source, explains how each person would complement the current lineup, and drafts an invitation.
**A person reviews and sends every invitation; the agent never contacts anyone.**

CS193T final project, Stanford, autumn 2026. Built with Claude Code (AI-written code, human-directed); see
[`BUILD_LOG.md`](BUILD_LOG.md) for every step and every mistake the AI made.

## The problem

SRC is a student-run undergraduate research conference (April 2027). The committee wants speakers who show
students many routes through research: people who moved from industry into academia, left and came back, started
companies, or left school and later earned a PhD, and people from community colleges, policy, the arts and
industry, not just the best-known names. Finding and checking such people takes hours of reading, and asking an AI
for names mostly returns people who are already famous. The committee's own first list had 7 names, all in tech
or science and most of them celebrities.

## What it does every day (3pm Pacific, GitHub Actions)

```
 nominations ─┐
 directories ─┼─► discover ─► fetch ─► extract ─► quote check ─► judge ─► career path ─► visibility ─► fit ─► draft ─► checker ─► digest ─► GitHub issue + email
 web search ──┘               polite   Model A       code       Model B     rules        Wikipedia,    rules  Model A  code +       (to Anjali)
                                                               (other co.)               ORCID, S2                     Model B
```

1. **Discover** candidates from committee nominations, 13 directory pages (Stanford lecturers, early-career
   fellowships, community colleges, industry labs, student-research conferences) and web search aimed at the
   career paths the lineup is missing. Directory harvesting keeps a person only if their name is on the page and
   their link is a real link on the page.
2. **Fetch** each bio page politely: robots.txt, an identifying user agent, a delay, never LinkedIn or social networks.
3. **Extract** (Claude Haiku 5.5): claims about the person, each with an exact quote.
4. **Quote check** (plain code): drop any claim whose quote is not on the page.
5. **Judge** (GPT-6 Luna, a different company): does the quote, read in its context, support the claim?
6. **Career path** from fixed rules; **visibility** from Wikipedia, citations (Semantic Scholar) and talks;
   **ORCID** job timeline when it clearly matches.
7. **Fit**: plain-rule points for filling a gap, being an emerging speaker, adding a field or institution type,
   minus overlap with confirmed speakers, each with a reason.
8. **Draft** a profile and invitation; the **checker** (code rules + the judge) flags unsupported facts and any
   promise of money, dates, rooms or travel.
9. **Follow-ups**: one polite follow-up after 7 days without reply; suggestions after scheduling declines;
   how many more invitations are needed at the current acceptance rate.
10. **Digest** as a GitHub issue assigned to the owner (GitHub emails it), optional SMTP email, and a copy in `digests/`.

Models are called through [Hopscotch](https://hopscotchlabs.ai), one OpenAI-compatible key for many vendors.

## Results

Full tables: [`eval/results/summary.md`](eval/results/summary.md). Small samples, so counts not percentages.

**E1, do the checks help?** On 12 labelled bio pages (7 emerging, 5 well-known), the extractor made 122 claims and
the grader judged all of them true. The first judge saw only the quote and rejected many true facts, mostly about
emerging speakers (kept 27 of 55 vs 49 of 67). Giving the judge the surrounding text fixed this: it now keeps 52 of
55 and 66 of 67, with no invented claims kept.

*(Further results are added as the experiments finish: judge on planted false claims, extractor comparison,
career-path rules, planted instructions, invitation checker, sources, directory harvesting.)*

## Run it

GitHub Actions runs it daily; nothing needs installing. To set it up on a copy of this repo:

1. Settings → Secrets and variables → Actions → add `HOPSCOTCH_API_KEY` and `OPENAI_API_KEY`
   (optional: `TAVILY_API_KEY`, `SMTP_USER`, `SMTP_PASSWORD`, `EMAIL_TO`).
2. Actions → Speaker Scout → **Run workflow** for a run now; otherwise it runs at 3pm Pacific.

Locally:

```bash
pip install -r requirements.txt
python -m pytest -q                         # 33 tests, free, no network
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
run. A full daily run costs about $0.50, almost all of it web search.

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
- Test samples are small (12 labelled pages). The labels were drafted with AI help; `checked_by` in `eval/gold/labels.yaml` shows which pages the owner has checked by hand.
- Some sites refuse automated readers or build pages with JavaScript; those people are missed.

## How AI was used to build it

Claude Code wrote most of the code from Anjali's plan and decisions; Anjali chose the goals, budgets, sources and
tradeoffs, and reviewed each change through pull requests. `BUILD_LOG.md` records each step, test result and
decision, and marks every **[AI error]**: a wrong model name, replies cut off by hidden reasoning tokens that only a
live run exposed, a page extractor that dropped names, a judge that hurt emerging speakers, a checker that flagged
everything, guessed URLs that did not exist.
