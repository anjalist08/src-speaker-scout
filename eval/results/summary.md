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

