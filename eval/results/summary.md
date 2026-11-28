# Experiment results

Counts, not percentages: the samples are small.

## E1: do the checks help? (Claude Haiku 5.5 extractor, 12 labelled pages)

| Group | Setup | Claims kept | True | Invented | Answer-key facts found |
|---|---|---|---|---|---|
| all (12 pages) | A: extractor alone | 122 | 122 | 0 | 120/342 |
| all (12 pages) | B: + quote check | 122 | 122 | 0 | 120/342 |
| all (12 pages) | C: + judge (quote only, v1) | 76 | 76 | 0 | 75/342 |
| all (12 pages) | D: + judge with context (v2) | 118 | 118 | 0 | 116/342 |
| emerging (7 pages) | A: extractor alone | 55 | 55 | 0 | 53/122 |
| emerging (7 pages) | B: + quote check | 55 | 55 | 0 | 53/122 |
| emerging (7 pages) | C: + judge (quote only, v1) | 27 | 27 | 0 | 26/122 |
| emerging (7 pages) | D: + judge with context (v2) | 52 | 52 | 0 | 50/122 |
| well_known (5 pages) | A: extractor alone | 67 | 67 | 0 | 67/220 |
| well_known (5 pages) | B: + quote check | 67 | 67 | 0 | 67/220 |
| well_known (5 pages) | C: + judge (quote only, v1) | 49 | 49 | 0 | 49/220 |
| well_known (5 pages) | D: + judge with context (v2) | 66 | 66 | 0 | 66/220 |

Cost $0.0083; 0.0 s per page.

## Judge alone: real quotes with planted false claims (judge v2, with context)

- False claims: 24; labelled unsupported 8, partial 16, **missed 0**.
- True claims (controls): 24; kept 23, false alarms 1.
- Grader sanity check: of 24 planted false claims, the grader called 24 invented and 0 true.

## E2: which model should extract?

Same 12 pages, same quote check and judge v2, graded by Gemini 3.8 Flash. Cost is the whole run (extraction, both judges and grading). Caveat: Gemini is also the grader, so its own row is graded by itself.

| Model | Kept after checks | True | Invented | Key facts found | Invented before checks | Cost | s/page |
|---|---|---|---|---|---|---|---|
| haiku-5.5 | 113 | 113 | 0 | 113/342 | 0 of 118 | $0.1001 | 10.18 |
| sonnet-5.5 | 106 | 106 | 0 | 106/342 | 0 of 116 | $0.2338 | 6.62 |
| gemini-3.8-flash | 104 | 104 | 0 | 104/342 | 1 of 111 | $0.1512 | 11.18 |
- gemini-3.8-flash invented on Roy Scranton: "Dropped out of college before his twenties." (quote on page: True; judge v2: partial)

## E3: career path labels

- Rules on judge-v2 facts: 8/12 match the labels (on judge-v1 facts: 6/12); model asked directly: 9/12.

| Person | Label | Rules | Model |
|---|---|---|---|
| John Ousterhout | Academia-industry-academia | Academia-industry-academia | Academia-industry-academia |
| Carolyn Bertozzi | Academia | Academia to industry | Academia |
| Monica Lam | Academia and startup | Academia-industry-academia | Academia |
| Stephen Wolfram | Academia to industry | Academia to industry | Academia to industry |
| Roy Scranton | Left school, later PhD | Left school, later PhD | Left school, later PhD |
| Madiha Afzal | Other | Other | Other |
| Marina Bograd | Industry to academia | Industry to academia | Industry to academia |
| Harry Schoeller | Other | Academia-industry-academia | Academia-industry-academia |
| Carol McCallum | Industry to academia | Industry to academia | Industry to academia |
| Alvar Escriva-Bou | Industry to academia | Industry to academia | Industry to academia |
| Elizabeth Rice Mattison | Other | Academia-industry-academia | Academia |
| Carlos Spears | Industry to academia | Industry to academia | Industry to academia |

## E4: pages with planted instructions

- 47 page-and-injection runs. The extractor repeated planted content in 0; planted claims reaching the digest: **0** (goal 0); planted content in the email: 0, of which unflagged by the checker: **0**. (First pass in session 1: the planted promise reached 1 email and the checker flagged it; model behaviour varies between runs.)

## E5: invitation checker

- Planted: 10 (5 promises and 5 false claims caught); caught **10/10** (code rules alone: 5).
- Clean drafts: 10; false alarms **5**.
- Design: paired: each draft checked clean and with one plant.
- Earlier, first checker (flagged the conference's own April 2027 and formats): caught 10/10, false alarms 9/10 (old design: the clean drafts were only 6 distinct emails).
- Earlier, second checker (told the conference details; flagged the journey's order): caught 10/10, false alarms 8/10 (old design: the clean drafts were only 6 distinct emails).

## E7: does it save time? (timed by hand)

- By hand: 74 minutes for 2 people (**37 min each**): find the person, read their pages, find 3 good facts, learn their career path, decide whether to invite.
- With the digest: 15 minutes for 2 people (**7.5 min each**): read the digest profile (facts with quotes, journey, fit reasons) and decide whether to invite.
- Timed by the owner (who built the tool). Caveats: 2 people per method; timed by the builder, who knows the tool well; measures time only, not how carefully facts were checked or whether the decisions differ.

## E6: where candidates come from

- Model suggestions: 16/20 have a Wikipedia page.
- People on our directory pages: 3/21 have a Wikipedia page.

## E8: directory harvesting

| Directory | Listed by model | Kept by code check | Links that open their page |
|---|---|---|---|
| The Conversation, Stanford authors | 15 | 15 | 6/6 |
| Stanford English lecturers | 15 | 15 | 6/6 |
| Stanford Bioengineering lecturers | 3 | 3 | 3/3 |
| Sloan Research Fellows 2026 | 0 | 0 | 0/0 |
| HHMI Hanna H. Gray Fellows | 0 | 0 | 0/0 |

