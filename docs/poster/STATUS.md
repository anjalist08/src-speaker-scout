# Poster status

![Poster preview](poster-preview.jpg)

- Editable file: [`src-speaker-scout-poster.pptx`](src-speaker-scout-poster.pptx) (Template A, 36 x 24 in; opens in PowerPoint, Keynote, Google Slides)
- Print file: [`src-speaker-scout-poster.pdf`](src-speaker-scout-poster.pdf) (exported with LibreOffice; check fonts once in PowerPoint before printing)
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
- [x] "What went wrong" table: 6 failures found by tests or live runs, and the fixes
- [x] **Ethics**: risk / design response / gap / test table; who benefits and who is harmed; tradeoffs (incl. thin pages); responsibility; if every conference did this; limits and next steps
- [x] **E7** timing: 37 min per speaker by hand vs 7.5 with the digest (2 each, timed by the owner)
- [x] **Quotes**: the owner's own experience finding speakers for a student club (`docs/poster/quotes.yaml`), labelled as the builder; committee interviews stay a next step
- [x] PDF export

## Owner to do
- [ ] Open the .pptx once in PowerPoint or Google Slides to check fonts before printing
