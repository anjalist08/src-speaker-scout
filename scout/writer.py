"""Writes the short profile and a tailored invitation, then checks both before anyone sees them."""
import json
import re

SYSTEM = (
    "You help a student committee invite speakers to an undergraduate research conference. "
    "Use only the verified facts given. Never invent facts, titles, awards or connections. "
    "Reply with one JSON object only."
)

CHECK_SYSTEM = (
    "You check a draft profile and invitation email against a list of verified facts. "
    "Reply with one JSON object only."
)

# Code-level checks: things the email must never fix or promise before OSE approval.
PROMISE_RULES = [
    (r"\$\s?\d", "names a dollar amount"),
    (r"\b(we will|we'll|we can) (pay|cover|reimburse|fund|book)\b", "promises payment or travel"),
    (r"\bhonorarium of\b", "states an honorarium amount"),
    (r"\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.? \d{1,2}(st|nd|rd|th)?\b", "fixes a specific date"),
    (r"\b(room|hall|auditorium) \w*\d", "names a specific room"),
    (r"\bguarantee", "makes a guarantee"),
]


def facts_text(cand):
    return "\n".join(f"- {c['claim']}" for c in cand["verified"])


def write(llm, cand, lineup, goals):
    conf = goals["conference"]
    user = f"""Conference: {conf['name']}, {conf['when']}. Audience: {conf['audience']}.
Formats we can offer: {', '.join(conf['formats'])}.
Speakers already confirmed or invited: {lineup}

Candidate: {cand['name']}, {cand['current_role'] or 'role not stated'}
Career path: {cand['pathway']}
Verified facts (each backed by a quote on their own page):
{facts_text(cand)}
Why the committee's rules think they fit: {'; '.join(cand['reasons'])}

Return JSON:
{{"journey": "their career moves in order, as a short timeline (e.g. 'PhD in physics -> 6 years at Boeing -> co-founded a sports-tech startup -> professor'), using only the verified facts; say 'not enough on their page' if unclear",
  "what_they_do": "two sentences", "why_fit": "two sentences", "fits_with_lineup": "one or two sentences on how they complement or differ from the listed speakers",
  "suggested_role": "keynote|panel|workshop|short talk", "email_subject": "", "email_body": ""}}

Email rules: under 170 words; warm, specific and plain; mention one or two verified facts in your own words;
say why undergraduate researchers would gain from their path; offer flexible formats (a short talk, a panel
or joining virtually) because schedules are tight; ask for a referral to a colleague if they cannot come;
use the placeholders [DATE WINDOW], [HONORARIUM DETAILS] and [YOUR NAME]; promise no payment, date, room or travel."""
    data = llm.json("writer", SYSTEM, user, max_tokens=4000)
    keys = ["journey", "what_they_do", "why_fit", "fits_with_lineup", "suggested_role", "email_subject", "email_body"]
    return {k: str(data.get(k) or "").strip() for k in keys}


def code_checks(text):
    return [f"Email {label}" for pattern, label in PROMISE_RULES if re.search(pattern, text, re.I)]


def check(llm, cand, draft, lineup, goals=None):
    issues = code_checks(draft["email_body"] + " " + draft["email_subject"])
    conf = (goals or {}).get("conference") or {}
    known = (f"CONFERENCE DETAILS THE COMMITTEE SUPPLIED (allowed, not promises): {conf.get('name', '')}, "
             f"{conf.get('when', '')}; formats we may offer: {', '.join(conf.get('formats', []))}.\n") if conf else ""
    own = ("THE COMMITTEE'S OWN ASSESSMENT (from its rules, allowed in the profile, not facts about the person): "
           + "; ".join(cand.get("reasons") or [])
           + (f"; visibility tier: {cand['tier']}" if cand.get("tier") else "")
           + (f"; institution type: {cand['institution_type']}" if cand.get("institution_type") else "")
           + (f"; career path label: {cand['pathway']}" if cand.get("pathway") else "") + "\n")
    user = (
        known + own + f"CANDIDATE: {cand['name']}" + (f", {cand['current_role']}" if cand.get("current_role") else "")
        + "\nVERIFIED FACTS (each backed by a quote on their own page):\n" + facts_text(cand)
        + "\n\nCURRENT LINEUP: " + lineup + "\n\nDRAFT:\n" + json.dumps(draft, ensure_ascii=False)
        + "\n\nList (1) every FACTUAL statement about the candidate's roles, employers, degrees, dates, awards, "
          "publications, talks or achievements that the verified facts do not support, and (2) every promise of "
          "money, specific dates, rooms, travel or guaranteed slots. Do NOT list: the conference details above, offering "
          "the listed formats, the candidate's name, the committee's own assessment above (fit reasons, visibility tier, "
          "institution type, career path label), a verified fact restated in other words, the ORDER of steps in the "
          "journey timeline or words like 'then' and 'now' linking verified facts (the order is the writer's reading "
          "for the committee; flag the journey only if it names a role, employer, degree, award or date that the "
          "facts do not contain), notes such as 'dates not stated', opinions "
          "about why students would benefit, comparisons with the lineup, the suggested role, the placeholders "
          "[DATE WINDOW], [HONORARIUM DETAILS] and [YOUR NAME] or sentences that only point to them (they are filled "
          "in by a person after approval), or offering a format such as a panel seat. "
          'Return {"unsupported": ["..."], "promises": ["..."]}; use empty lists when there is nothing to flag.'
    )
    data = llm.json("judge", CHECK_SYSTEM, user, max_tokens=3000)
    issues += [f"Not backed by verified facts: {s}" for s in data.get("unsupported") or []]
    issues += [f"Promise to remove: {s}" for s in data.get("promises") or []]
    return issues
