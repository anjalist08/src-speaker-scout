"""Turns a run result into the markdown digest the committee reads (GitHub issue, email and digests/ file)."""

FOOTER = (
    "---\n*Nothing in this digest has been sent to anyone. A committee member reviews every candidate and sends "
    "every email. Facts come only from each person's own public page: \"quote found\" means the quote is on the page "
    "and a second model from another vendor agreed it supports the claim, not that the fact is current. "
    "The tool never guesses gender, race or other identity. Do not promise money, dates, rooms or travel before OSE approval.*"
)


def _yn(v):
    return {True: "yes", False: "no", None: "unknown"}[v]


def _money(x):
    return f"${x:,.2f}"


def glance(i, c):
    """One line per person: name, role and organisation, where they are, how visible, career path."""
    role = c.get("current_role") or "role not stated"
    where = (c.get("location_text") or "").split(" (from")[0]
    journey = ((c.get("draft") or {}).get("journey") or "").strip()
    journey = (journey[:110] + "...") if len(journey) > 110 else journey
    return (f"{i}. **{c['name']}**: {role}  \n" + (f"   *{journey}*  \n" if journey else "") +
            f"   {where or 'location unknown'} · {c.get('sector', '')} · {c.get('tier', '')} · {c['pathway']}"
            + (f" · **check the page is current (newest year {c['newest_year']})**" if c.get("dated") else ""))


def candidate_md(i, c):
    out = [f"### {i}. {c['name']}" + (f": {c['current_role']}" if c["current_role"] else "")]
    vis = (f"Wikipedia page: {_yn(c['wikipedia'])}; talks on their page: {c['talks']}"
           + (f"; citations: {c['citations']:,}" if isinstance(c.get("citations"), int) else ""))
    out += [
        f"- **Career path:** {c['pathway']} ({c['pathway_why']})",
        f"- **Visibility:** {c.get('tier', 'emerging' if c['emerging'] else 'established')} ({vis})",
        f"- **Location:** {c.get('location_text', 'unknown')}",
        f"- **Field:** {', '.join(c['fields']) or 'not stated'}; **stage:** {c['career_stage']}; "
        f"**institution type:** {c['institution_type']}",
        f"- **Found via:** {c['source_label'] or c['source']}; **bio page:** {c['url']} (read {c['fetched_at'][:10]})",
        f"- **Fit score {c['points']:+d}:** " + ("; ".join(c["reasons"]) or "no strong signals"),
    ]
    d = c.get("draft") or {}
    if d:
        out += ["", f"**Journey.** {d.get('journey') or 'not stated'}", "",
                f"**What they do.** {d['what_they_do']}", "",
                f"**Why they fit.** {d['why_fit']}", "",
                f"**With the current lineup.** {d['fits_with_lineup']}  *Suggested role: {d['suggested_role']}.*"]
    out += ["", f"<details><summary>Facts: {len(c['verified'])} quote found and confirmed, "
                f"{len(c['partial'])} unconfirmed, {len(c['no_quote']) + len(c['unsupported'])} dropped</summary>", ""]
    for f in c["verified"]:
        out.append(f"- {f['claim']}  \n  > \"{f['quote']}\"")
    for f in c["partial"]:
        out.append(f"- *Unconfirmed:* {f['claim']} (judge: {f['why']})  \n  > \"{f['quote']}\"")
    if c["no_quote"]:
        out.append(f"- Dropped {len(c['no_quote'])} claim(s) whose quote is not on the page.")
    if c["unsupported"]:
        out.append(f"- Dropped {len(c['unsupported'])} claim(s) the judge found unsupported.")
    out += ["", "</details>"]
    if c.get("orcid"):
        from .enrich import timeline_text

        out += ["", f"<details><summary>ORCID record ({c['orcid']['url']}): their own list of jobs and degrees</summary>", ""]
        out += [f"- {row}" for row in timeline_text(c["orcid"])] + ["", "</details>"]
    if d:
        out += ["", "<details><summary>Draft invitation (edit before sending)</summary>", "",
                f"**Subject:** {d['email_subject']}", "", d["email_body"], "", "</details>"]
    issues = c.get("issues") or []
    out.append("")
    out.append(("> **Checker flags. Fix these before sending:**\n" + "\n".join(f"> - {x}" for x in issues))
               if issues else "> Checker: no unsupported claims or promises found.")
    return "\n".join(out)


def render(r):
    cands = r["candidates"]
    goals = r["goals"]
    fc = r["forecast"]
    lines = [
        f"# SRC Speaker Scout digest, {r['date']}",
        "",
        f"**{len(cands)} new candidate(s)** from {r['pages_fetched']} pages read "
        f"({r['candidates_considered']} leads). Emerging speakers in the lineup: {r['emerging_share']:.0%} "
        f"(goal {goals.get('emerging_share', 0.33):.0%}). Confirmed {fc['confirmed']} of "
        f"{goals.get('target_speakers', 8)}; pending {fc['pending']}; send about **{fc['invites_needed']} more "
        f"invitation(s)** at a {fc['rate']:.0%} acceptance rate" + (" (assumed until 3 replies)" if fc["rate_is_assumed"] else "") + ".",
        "",
        "| Career path | Have | Target |",
        "|---|---|---|",
    ]
    lines += [f"| {row['pathway']} | {row['have']} | {row['target']} |" for row in r["coverage"]]
    lines += ["", "## At a glance", ""]
    if not cands:
        lines.append("No new candidates today. See run notes below.")
    for i, c in enumerate(cands, 1):
        lines.append(glance(i, c))
    lines += ["", "## Details", ""]
    for i, c in enumerate(cands, 1):
        lines += [candidate_md(i, c), ""]
    if r["link_only"]:
        lines += ["## Nominations to read by hand", ""]
        lines += [f"- {n['hint_name']}: {n['url'] or 'no link'} ({n['source_label']}). Not fetched "
                  "(social network or no link)." for n in r["link_only"]]
        lines.append("")
    lines += ["## Follow-ups due", ""]
    if r["followups"]:
        for f in r["followups"]:
            lines += [f"<details><summary>{f['name']}: invited {f['invited_on']}, {f['days_waiting']} days, no reply. "
                      "One polite follow-up (the only one)</summary>", "", "```", f["draft"], "```", "", "</details>"]
    else:
        lines.append("None due.")
    lines += ["", "## Scheduling declines", ""]
    if r["declines"]:
        lines += [f"- **{d['name']}** declined ({d['decline_reason']})." for d in r["declines"]]
        lines += ["", "Options: " + " ".join(r["decline_suggestions"])]
    else:
        lines.append("None.")
    bud, tot, run = r["budget"], r["spend_total"], r["spend_run"]
    lines += ["", "## Run notes", "",
              f"- Search backend: {r['search_backend']}. Time: {r['seconds']} s.",
              f"- Cost this run: Hopscotch {_money(run['hopscotch'])}, OpenAI {_money(run['openai'])}. "
              f"Totals: Hopscotch {_money(tot['hopscotch'])} of the {_money(bud.get('hopscotch', 0))} stop, "
              f"OpenAI {_money(tot['openai'])} of the {_money(bud.get('openai', 0))} stop."]
    for h in r["harvest"]:
        lines.append(f"- Directory {h['name']}: {h['found']} people listed"
                     + (f", {h['dropped']} dropped (name or link not on the page)" if h.get("dropped") else "")
                     + (f" ({h['note']})" if h.get("note") else ""))
    for s in r["skipped"]:
        lines.append(f"- Skipped {s['url']}: {s['skip']}")
    lines += [f"- {n}" for n in r["notes"]]
    lines += ["", FOOTER]
    return "\n".join(lines)
