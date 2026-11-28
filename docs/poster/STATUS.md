# Poster status

![Poster preview](poster-preview.jpg)

- Editable file: [`src-speaker-scout-poster.pptx`](src-speaker-scout-poster.pptx) (Template A, 36 x 24 in; opens in PowerPoint, Keynote, Google Slides)
- Print file: [`src-speaker-scout-poster.pdf`](src-speaker-scout-poster.pdf) (exported with LibreOffice; check fonts once in PowerPoint before printing)
- Regenerate from the latest results: `python poster/build_poster.py --render` (numbers come from `eval/results/`)
- Digest screenshot: `python tools/render_digest.py digests/<date>.md` (names blurred), then rebuild
- Live-digest counts: `python tools/digest_stats.py`, then rebuild

## Done
- [x] Title, author, Stanford seal (Template A)
- [x] **Context**: the problem, users, SRC's own history (2016-2026 programs; "the people behind the research"), why AI fits, what it cannot do; what the committee gets; how it could change practice
- [x] **Digest screenshot**: the "At a glance" list from the latest live digest, names blurred
- [x] **Live digests so far**: location, visibility tier and career path counts over all committed digests
- [x] **Technical**: 12-step multi-agent pipeline diagram (3 vendors, code vs model); "why these tools" table
- [x] **E1** before/after chart: true facts kept for emerging vs well-known speakers (judge v1 vs v2)
- [x] **Judge alone**: 0/24 planted false claims passed as fact; 1/24 true claims wrongly rejected
- [x] **E3** career paths: rules 8/12, model alone 9/12
- [x] **E4** planted instructions (re-scored with the fixed scorer)
- [x] **E5** invitation checker (re-run with the fixed checker; first version's false alarms shown alongside)
- [x] **E2** model report card: Haiku 5.5 vs Sonnet 5.5 vs Gemini 3.8 Flash
- [x] "What went wrong" table: 6 failures found by tests or live runs, and the fixes
- [x] **Ethics**: risk / design response / gap / test table; who benefits and who is harmed; tradeoffs (incl. thin pages); responsibility; if every conference did this; limits and next steps
- [x] PDF export

## Owner to do
- [ ] 1-2 quotes from committee members (replaces the orange box at the bottom right)
- [ ] Approve the digest screenshot (names are blurred, but job titles can still identify people; swap or remove if you prefer)
- [ ] E7 minutes per speaker by hand vs with the tool (needs a person; stays under next steps if not done)
- [ ] Open the .pptx once in PowerPoint or Google Slides to check fonts before printing
