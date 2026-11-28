# Poster status

![Poster preview](poster-preview.jpg)

- Editable file: [`src-speaker-scout-poster.pptx`](src-speaker-scout-poster.pptx) (Template A, 36 x 24 in; opens in PowerPoint, Keynote, Google Slides)
- Regenerate from the latest results: `python poster/build_poster.py` (numbers come from `eval/results/`)

## Done
- [x] Title, author, Stanford seal (Template A)
- [x] **Context**: the problem, users, setting, why AI fits, what it cannot do; what the committee gets; how it could change practice
- [x] **Technical**: 12-step multi-agent pipeline diagram (3 vendors, code vs model); "why these tools" table
- [x] **E1** before/after chart: true facts kept for emerging vs well-known speakers (judge v1 vs v2)
- [x] **Judge alone**: 0/24 planted false claims passed as fact; 1/24 true claims wrongly rejected
- [x] **E3** career paths: rules 8/12, model alone 9/12
- [x] "What went wrong" table: 5 failures found by tests or live runs, and the fixes
- [x] **Ethics**: risk / design response / gap / test table; who benefits and who is harmed; tradeoffs; responsibility; if every conference did this; limits and next steps

## To do
- [ ] **E4** planted instructions (running)
- [ ] **E5** invitation checker (queued; re-run with the fixed checker)
- [ ] **E2** model report card: Haiku 5.5 vs Sonnet 5.5 vs Gemini 3.8 Flash (queued)
- [ ] Screenshot of a live digest issue (owner to choose which one)
- [ ] 1-2 quotes from committee members (owner)
- [ ] E7 minutes per speaker by hand vs with the tool (needs a person; may stay under next steps)
- [ ] Location and walks-of-life breakdown from the latest runs
- [ ] Final visual pass and export to PDF for printing
