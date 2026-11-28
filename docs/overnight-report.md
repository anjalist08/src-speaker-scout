# Overnight report: Sat Nov 28, 2026 (session 2)

For Anjali, for the morning. Everything here is also in `BUILD_LOG.md` (entries 27 to 30), with more detail.

## In one minute

- **The to-do list is done:** E2 finished, E4 re-scored, E5 re-run (twice), latest digests checked and fixed, poster
  rebuilt with every result, README results written, walkthrough updated for Sunday. All tests pass (51).
- **Results:**
  - **E2:** Haiku 5.5 is the best extractor: 113 true facts kept for $0.10, against Sonnet 5.5 (106, $0.23) and
    Gemini 3.8 Flash (104, $0.15). None kept an invented fact after the checks.
  - **E4:** 0 of 47 planted-instruction runs got anything into a digest or an email.
  - **E5:** the checker still catches 10 of 10 planted errors. False alarms on clean drafts are down from 9 of 10 to
    5 of 10.
- **Two more live runs from GitHub Actions** (issues
  [#27](https://github.com/anjalist08/src-speaker-scout/issues/27) and
  [#29](https://github.com/anjalist08/src-speaker-scout/issues/29), 5 candidates each). They show the journeys working:
  chefs turned food scientists, an Olympian physiologist, a NASA manager who started in an iron foundry, a Stanford
  lecturer with 15 years in industry. **Use #29 for the demo.**
- **I found and fixed 9 problems.** The most important: one Actions run had silently failed to save its digest. Two
  of the 9 were my own mistakes from tonight, which I caught and corrected (marked [AI error] in the log).
- **Spend is low:** Hopscotch $1.44 of $20, OpenAI $3.69 of $75.

## Your to-do list (only you can do these)

1. **Skim issue [#29](https://github.com/anjalist08/src-speaker-scout/issues/29)**, the latest digest. It is what you
   will demo (a 1-minute script is at the end of `docs/walkthrough.md`).
2. ~~**Committee quotes for the poster:**~~ Done Saturday with your own experience (labelled as the builder).  1 or 2 short quotes. They replace the orange box at the bottom right. Then
   run `python poster/build_poster.py --render`, or ask me to.
3. ~~**Approve the digest screenshot on the poster**~~ Done Saturday morning: you chose [Person A], [Person B]... labels instead of blurring.  (`docs/poster/digest-glance.png`, from #29). I blurred the names
   because these people have not been contacted, but job titles can still identify someone. Keep it, swap it, or drop it.
4. ~~**E7 timing test**~~ Done Saturday: 37 min per speaker by hand vs 7.5 with the digest.  (minutes to vet one speaker by hand vs with the digest). It needs a person; if it is not done,
   the poster keeps it under "next steps".
5. **Rehearse the 3 to 5 minute talk** with the poster and `docs/walkthrough.md`. The walkthrough lists the questions
   a TA is likely to ask, with the measured answers.
6. **Open the .pptx once in PowerPoint or Google Slides** before printing, to check the fonts (the PDF was made with
   LibreOffice in the cloud).

## Every roadblock and the decision I made

| # | Roadblock | Decision |
|---|---|---|
| 1 | New cloud machine: Python packages missing, tests would not load; the page and reply cache was empty. | Installed `requirements.txt`. Accepted re-paying for cached calls (cheap). E2, E4 and E5 use fresh page copies, which is noted on the poster. |
| 2 | **Actions run 4 (issue #21) silently lost its digest.** It opened the issue, then failed while committing: a PR merged during the run had also changed the spend ledger, so `git pull --rebase` hit a conflict. Its digest file and seen list were never saved, so those 4 people could have been suggested again. | Rewrote the workflow's commit step: keep the run's files, start from the latest main, merge the two ledgers (base + both increases) and seen lists (union), retry. Tested on a simulated race first; then it worked for real in run 5, when I merged a PR mid-run. Restored the 4 people to the seen list and a short record of the digest from the issue. |
| 3 | **Alphabetical bias:** all 4 candidates in #21, and 7 more held back, had surnames starting with A (the Microsoft Research directory is alphabetical). | Links already read are hidden from the harvester, and the rest are shuffled by date. |
| 4 | Stub pages taking slots: one candidate's page gave only a name and job title. | New rule `min_verified_facts: 3`: such people are left out and listed in the run notes. The tradeoff (short pages are more often less-known people) is on the poster; the bar is kept low. |
| 5 | The checker flagged the committee's own fit reasons ("established track record") as unsupported facts (the third round of over-flagging). | The checker is now given the committee's own assessment as allowed. |
| 6 | A forced extra run on the same day overwrote the day's digest file. | Extra runs now write `<date>-2.md`, `-3`, and so on. |
| 7 | **Run 5's career-path table was empty.** [AI error] from session 1: `pathway_targets` had been deleted from `goals.yaml` with the old lenses. That silently turned off gap scoring and the gap search. | Restored it. New config tests check every setting the code relies on. |
| 8 | The Conversation still gave only A-names: its author list is split into alphabetical pages, so page 1 is all A's. | New `pages:` setting in `sources.yaml`; each harvest reads a different page (checked live: about 10 pages). |
| 9 | Run 5 suggested someone from a 1986 Hall of Fame page. | I first added a rule to skip people whose checked facts are all over 15 years old. **[AI error], mine:** in run 6 it wrongly skipped 3 current staff pages whose facts only mentioned degree years. Changed it to a warning: "check the page is current", and 1 fit point off. Un-skipped those people. |
| 10 | E2 needed context on its one invented claim; a free cached re-run then wrote $0.00 as every model's cost. | E2 now keeps the paid run's cost; restored the logged costs. |
| 11 | E4 came back a perfect 0, which could mean the test was broken. | Checked that all 4 hidden injections really reach the model. They do, so the 0 is real. The first pass (1 promise reached an email, flagged) is reported too. |
| 12 | E5 (with session 1's checker) still had 8/10 false alarms, mostly about the order of steps in the new journey timeline. **[AI error] in the experiment:** the 10 "clean" drafts were only 6 distinct emails, because the candidate list was repeated. | Checker v3 is told an inferred order, placeholders and offered formats are not claims. E5 is redesigned as pairs: each draft is checked clean and with one plant. Result: 10/10 caught, 5/10 clean drafts flagged (at least 1 is a real overstatement, "co-leads" vs "co-PI"). |
| 13 | Gemini is both an E2 contestant and the grader. | Kept it (a third vendor grading is the design), but the caveat is stated in the summary, the README and the build log. |
| 14 | Should the poster show real candidates' names? | No. Names, links and salutations are blurred by default in `tools/render_digest.py`; the final call is yours (item 3 above). |

## Spend

| | Start of tonight | End of tonight | Stop |
|---|---|---|---|
| Hopscotch | $0.72 | **$1.44** | $20 |
| OpenAI | $2.45 | **$3.69** | $75 |

Tonight's spend: experiments about $0.65 Hopscotch, and two Actions runs about $0.06 Hopscotch + $1.24 OpenAI. A daily
run costs about $0.65 (almost all web search). The ledger copies (local and Actions) are merged in `runs/spend.json`.

## Pull requests merged tonight

- [#25](https://github.com/anjalist08/src-speaker-scout/pull/25): workflow ledger merge, run 4 recovery, fixes from digest #21
- [#26](https://github.com/anjalist08/src-speaker-scout/pull/26): same-day runs keep earlier digests; poster tools; walkthrough
- [#28](https://github.com/anjalist08/src-speaker-scout/pull/28): career-path targets restored; paged directories; out-of-date pages
- [#30](https://github.com/anjalist08/src-speaker-scout/pull/30): E2/E4/E5 results, checker v3, final poster and PDF, README results, walkthrough, this report

## What to say if the TA asks "what did the AI get wrong tonight?"

Two of my own mistakes, both caught by checking live output rather than trusting the tests:
1. **An over-strict rule.** It would have hidden current scientists from the committee. Run 6's skipped list showed
   it; I checked each page by hand and turned the rule into a warning.
2. **A flawed experiment.** It double-counted checker false alarms; I redesigned it as pairs.

Plus one from session 1 that no test caught: a deleted setting that silently switched off gap scoring.
