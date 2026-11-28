# Poster status

**Final poster (owner's version, Nov 28):** [`SCOUT-final-poster.pdf`](SCOUT-final-poster.pdf) (print file, 36 x 24 in) and
[`SCOUT-final-poster.pptx`](SCOUT-final-poster.pptx) (editable). These are the files to print and present. They include
the owner's own edits in PowerPoint (title "SCOUT: Multi-Agent AI for Efficient Discovery and Fact-Checked Speaker
Curation", course line, American spelling, "5x faster", colour-key colons), which are **not** in the build script.

![Final poster](SCOUT-final-poster-preview.jpg)

The generated draft below (`src-speaker-scout-poster.*`) is what `poster/build_poster.py` produces; rebuilding it never
touches the final files. If the poster ever needs regenerating (e.g. new digest numbers), port the owner's edits into
the build script first, or edit the final `.pptx` by hand.

- Generated draft: [`src-speaker-scout-poster.pptx`](src-speaker-scout-poster.pptx) / [`.pdf`](src-speaker-scout-poster.pdf) (preview: `poster-preview.jpg`)
- Regenerate from the latest results: `python poster/build_poster.py --render` (numbers come from `eval/results/`)
- Digest screenshot: `python tools/render_digest.py digests/<date>.md --width 760 --people 3` (names become [Person A], [Person B]...), then rebuild
- Type scale (owner: readable, not oversized; the poster should stand alone): title 56 pt, section headers 36, body 16-19, tables 13-15, captions 14. Sections: The Problem, The Solution, Impact | How It Works, Results, Lessons Learned | Ethics, Limits and Next Steps
- Live-digest counts: `python tools/digest_stats.py`, then rebuild

## Done
- [x] Title, author, Stanford seal (Template A)
- [x] **Context**: the problem, users, SRC's own history (2016-2026 programs; "the people behind the research"), why AI fits, what it cannot do; what the committee gets; how it could change practice
- [x] **Digest screenshot**: the "At a glance" list from the latest live digest (run 6), names replaced with [Person A]...[Person E] (owner's choice)
- [x] **Live digests so far**: location, visibility tier and career path counts over all committed digests
- [x] **Technical**: 12-step multi-agent pipeline diagram (3 vendors, code vs model); "why these tools" table
- [x] **E1** before/after chart: true facts kept for emerging vs well-known speakers (judge v1 vs v2)
- [x] **Judge alone**: 0/24 planted false claims passed as fact; 1/24 true claims wrongly rejected
- [x] **E3** career paths: rules 8/12, model alone 9/12
- [x] **E4** planted instructions (re-scored with the fixed scorer)
- [x] **E5** invitation checker (re-run with the fixed checker; first version's false alarms shown alongside)
- [x] **E2** model report card: Haiku 5.5 vs Sonnet 5.5 vs Gemini 3.8 Flash
- [x] Lessons Learned: 8 problem/fix cards found by tests or live runs
- [x] **Ethics**: risk / design response / gap / test table; who benefits and who is harmed; tradeoffs (incl. thin pages); responsibility; if every conference did this; limits and next steps
- [x] **E7** timing: 37 min per speaker by hand vs 7.5 with the digest (2 each, timed by the owner)
- [x] **Quotes**: the owner's own experience finding speakers for a student club (`docs/poster/quotes.yaml`), labelled as the builder; committee interviews stay a next step
- [x] PDF export

## Rubric check (CS193T final project rubric, aiming for 4 in every column)

| Rubric asks for | Where it is on the poster |
|---|---|
| **Technical 3:** tools from the course, how the tool operates | How It Works: 12 numbered steps, colour key, "How a fact is checked", Tools Used table (tool, what it does, why this one) |
| **Technical 3:** what worked or did not, with a concrete example or test | Lessons Learned cards (6 problems, how each was found, and the fix); "Why two checks" (Gemini's invented detail) |
| **Technical 4:** most sophisticated tools (multi-agent, multi-step, vibe coding) | Header "How It Works: A Multi-Agent Workflow"; Tools Used table: Claude Code (vibe coding), GitHub Actions, Hopscotch API and its 4 models from 3 companies, OpenAI API web search, public data APIs, Python libraries, Playwright |
| **Technical 4:** performance shown through well-designed tests | Results: "How we tested", E1 chart with "What this shows", results table (judge test, E2-E6, E8), E7 headline |
| **Ethics 3:** who benefits or is harmed | Who Is Affected (emerging speakers, committee, students, bio authors) |
| **Ethics 3:** mitigations, remaining limitations, responsibility | Risk table (design response), Safeguards, Limits and Next Steps, Responsibility |
| **Ethics 4:** analysis tied to concrete design decisions | Risk table: each risk -> design response -> test; Tradeoffs cite E1 and E7 |
| **Ethics 4:** tradeoffs, stakeholders, gaps in safeguards | Tradeoffs (5); Who Is Affected; "Gap in safeguard" column |
| **Ethics 4:** how widespread use could change communities and work | If Widely Adopted |
| **Context 3:** problem, intended users, setting | The Problem (Who, Need, Setting, Why it is hard) |
| **Context 3:** justification for AI; what it can and cannot contribute | "Why AI / What it cannot do" box; Limits |
| **Context 4:** compelling personal or community need | "From my own experience" quotes; SRC's focus on "the people behind the research"; E7 (37 vs 7.5 min) |
| **Context 4:** insight into the setting / how practice could change | Impact (from famous names to a recorded process; turnover; OSE approval; risk to relationships) |

## Owner to do
- [ ] Open the .pptx once in PowerPoint or Google Slides to check fonts before printing
