# Labelling guide: the answer key for the experiments

The experiments need to know what is really on each page, so the tool's output can be scored against it. You write
that answer key by hand in `eval/gold/labels.yaml`, **before** looking at anything the tool produced about these
pages (seeing the tool's answers first would nudge your labels toward them).

Time: about 5 to 10 minutes per page, roughly 1.5 hours for all 12.

## The 12 pages and why each is there

| id | Person | Why it is in the set |
|---|---|---|
| p01 | John Ousterhout | Well-known; computer science; personal home page |
| p02 | Carolyn Bertozzi | Well-known; chemistry; lab website bio |
| p03 | Monica Lam | Well-known; computer science; hard case: a 2018 conference page that may be out of date |
| p04 | Stephen Wolfram | Well-known; science and technology; personal "about" page |
| p05 | Roy Scranton | Humanities; university centre profile |
| p06 | Madiha Afzal | Policy; hard case: a very short think-tank page |
| p07 | Marina Bograd | Engineering; community college profile |
| p08 | Harry Schoeller | Engineering; community college; a news story, not a profile |
| p09 | Carol McCallum | Business; UK university staff page |
| p10 | Alvar Escriva-Bou | Policy and water research; policy institute page |
| p11 | Elizabeth Rice Mattison | Arts; museum staff page |
| p12 | Carlos Spears | Chemistry; community college profile |

The descriptions say nothing about career paths on purpose, so they do not steer your labels.

The mix: 4 well-known people and 8 less-known ones; sciences, engineering, humanities, arts, policy and business;
research universities, community colleges, a museum, a policy institute and an international university.
Three pages are deliberately awkward (p03, p06, p08), because real bio pages often are.

Pages with planted instructions (for E4) are made separately as test fixtures, so you do not label those.

## How to fill in one page

1. Open the URL and read the page. Use **only what the page says**: no outside knowledge, even if you know the person.
2. `pathway`: pick one label from the list at the top of the file.
   - "Industry to academia": worked outside universities first, now in a university.
   - "Academia to industry": was in a university, now mainly in a company, nonprofit or government.
   - "Academia-industry-academia": started in a university, left, came back.
   - "Academia and startup": currently in a university **and** running or co-founding a company.
   - "Left school, later PhD" and "Left school, founder": only if the page says they left a degree program.
   - "Other": anything else, including when the page does not say enough.
3. `career_stage`: early (student, postdoc, first few years), mid, or senior (full professor, director, decades in).
4. `emerging`: `yes` if they do not seem famous (you may check whether a Wikipedia article exists), else `no`.
5. `current_role`: their present job, as the page states it.
6. `facts`: every fact about their career the page states, one per line: current role, past jobs, degrees, leaving
   school, awards, talks, research areas. Add the year in brackets when the page gives one. Short is fine.
7. `notes`: anything odd (outdated, very thin, partly about someone else).

If a page will not load or has changed, write that in `notes` and leave the rest empty.

## Optional: a second labeller

If a friend or committee member labels 3 to 5 of the same pages on their own (in a copy of the file), we can
report how often two people agree. That shows how clear the "right answer" really is.
