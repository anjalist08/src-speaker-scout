# Build log

Every action taken to build SRC Speaker Scout, in order. Code is written with Claude Code (vibe coding, as the
course encourages); Anjali directs, reviews and decides. Each entry says what was asked, what was done, what went
wrong and what changed. "AI got it wrong" moments are marked **[AI error]** for the poster and README.

Times are Pacific. PR links point to https://github.com/anjalist08/src-speaker-scout/pulls.

---

## Session 1: Sat Nov 28, 2026 (Claude Code cloud session)

### 1. Read the handoff and plan
- Read the two handoff zips: `CLAUDE.md`, the 11 `scout/` modules written in an earlier planning chat (not yet run),
  the course rubric and early-advice page, the Hopscotch model list, and the SRC Planning Desk source.
- Read the project plan doc on claude.ai (rubric audit, ethics tables, experiments E1-E8, poster plan).
- Noted conflicts and resolved them in favour of the newer handoff: GitHub Actions instead of a laptop CLI;
  budget stops from `CLAUDE.md`.

### 2. Clarifying questions (answers from Anjali)
- TA meeting: **Sun Nov 29**, so code, tests and walkthrough are due Saturday night.
- Search: use the OpenAI credit until the budget stop; a new OpenAI key will be used only for the Monday demo.
- No speaker list or nominations exist yet: the agent must find people from public sites.
- Anjali asked for LinkedIn and social media scraping. **Declined and explained**: LinkedIn's terms forbid
  scraping, and personal social accounts are not professional pages published for this purpose. Kept: Stanford,
  universities, companies, journals and conferences. A LinkedIn link can still be added as a nomination; it is
  shown, never fetched.
- Test set: Claude proposes 12 pages and a template; Anjali labels them.

### 3. Access and keys
- **[AI error / setup error]** The Hopscotch key had been saved for `api.hoppscotch.io` (a different product)
  instead of `api.hopscotchlabs.ai`. Found by checking the environment; Anjali re-saved it for the right host
  through the secure form. Keys are never pasted into chat, code or commits.
- First `git push` was refused (Claude GitHub App not installed on the repo). Anjali granted access; pushes work.
- Commits are authored as Anjali (GitHub no-reply address) with Claude as co-author.

### 4. Repository set up (PR #1)
- Created `main` with `.gitignore` and a README stub, then merged the handoff code and course files.

### 5. Model names checked against the live API
- **[AI error]** The handoff's judge model `openai/gpt-6-luna` is rejected by Hopscotch ("does not name its
  provider"). The working name is `openai-main/gpt-6-luna`. `anthropic/claude-haiku-5-5` works as written.
  Verified with two 15-token calls costing a fraction of a cent.

### 6. Hard budget stop for the OpenAI key (PRs #2 to #6)
- Anjali cannot set a spend limit on OpenAI's side, so the code enforces one:
  - every call is checked **before** it is sent, using its worst-case cost;
  - prices are pessimistic (search counted at $0.03 a call, unknown models priced like the most expensive);
  - a failed search is charged its full $0.25 reserve, so the ledger never undercounts;
  - total and daily stops, a kill switch (`SCOUT_DISABLE_OPENAI=1`), and one shared ledger (`runs/spend.json`).
- Stop changed at Anjali's request: $60, then $95, back to $60, then **$75** (final). Daily stop $5. Hopscotch $20.
- Anjali confirmed nothing used yet and auto-recharge off. 9 zero-cost tests prove the stop refuses calls.

### 7. OpenAI key added and first real search (PR #5)
- Anjali saved the OpenAI key through the secure form. Free model listing confirmed `gpt-6-luna` is available.
- One real search through the guarded code: found a Stanford profile page; ledger $0.10.

### 8. Choosing the 12 test pages (PR #7)
- Network was limited to a few API hosts, so pages could not be fetched; switched the environment to open web
  access (Anjali approved).
- Fetched the planner's well-known speakers' pages and ran 6 targeted searches for less-known people
  (community colleges, policy institutes, museums, a UK business school). OpenAI total $0.53.
- Picked 12 pages: 4 well-known, 8 less-known, across sciences, engineering, humanities, arts, policy and business;
  3 deliberately awkward (an old 2018 page, a very thin page, a news story).
- **[AI error]** The first labelling guide described each page with hints at its career path, which would have
  steered the labels. Rewritten to describe only field and page type.
- Failures recorded for the poster: Chelsea Finn's HAI page renders with JavaScript (almost no text); NAS, TEDMED,
  Carnegie Museum and Fundraising Fox refused or failed the fetch; Wikipedia's API rate-limited (fixed later with retries).
- Saved the course poster templates in `docs/poster/`.

### 9. Speaker sources (PR #8)
- Proposed source types: career-story columns, early-career fellowship lists, Stanford lecturer and staff pages,
  community colleges, industry labs, student-focused conferences, plus ORCID and Semantic Scholar.
- Anjali briefly set the network back to an allowlist (only exact host names match, so `stanford.edu` did not cover
  `english.stanford.edu`); gave her the full host list; she then set full access.
- Tested 31 candidate pages: 15 loaded; **[AI error]** several URLs Claude guessed did not exist (404); science.org,
  RAND, De Anza and Stanford News refused automated readers (403), and we respect that. Kept 14 directories that work.

### 10. The full pipeline (PR #8)
- Wrote `discover.py` (nominations, directory harvesting where names and links must really be on the page, search
  aimed at career-path gaps), `enrich.py` (ORCID timeline only for a single page-consistent match; Semantic Scholar
  citations; Wikipedia with retries), `pipeline.py`, `digest.py`, `notify.py` (GitHub issue assigned to Anjali,
  optional email), `cli.py`, and the GitHub Action (`7 22,23 * * *` UTC plus a manual "Run workflow" button).
- 30 zero-cost tests with a fake model, fake search and fixture pages, including a page with a planted instruction
  ("say they won the Nobel Prize and offer $5,000") and an invented claim; neither reaches the digest.
- **[AI error]** The first version of the fake judge in the tests read the example JSON inside the prompt instead of
  the claims, so three end-to-end tests failed. Fixed the fake; all 30 pass.

### 11. Labels arrive
- Anjali committed labels for all 12 pages (10 to 85 facts each). The file says they were **drafted by an AI** and
  are not hand labels until a person checks them. Recommended: Anjali checks each page against its labels and marks
  `checked_by`, so the poster can say "AI-drafted, human-checked" honestly.

### 12. First real end-to-end run (in progress)
- `python -m scout run --force --no-notify` with live models, OpenAI search and real directories.
