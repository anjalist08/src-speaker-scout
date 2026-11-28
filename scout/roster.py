"""The committee's speaker list (data/roster.csv): statuses, coverage, follow-ups and invitation math."""
import csv
import datetime
import math

FIELDS = ["name", "status", "pathway", "field", "career_stage", "emerging", "institution_type",
          "invited_on", "replied_on", "decline_reason", "notes", "source_url"]
STATUSES = ["Suggested", "Approved", "Invited", "Confirmed", "Declined", "Do not contact"]
ACTIVE = ("Confirmed", "Invited")


def load(path):
    if not path.exists():
        return []
    with path.open(newline="") as f:
        rows = [{k: (r.get(k) or "").strip() for k in FIELDS} for r in csv.DictReader(f)]
    return [r for r in rows if r["name"] and not r["name"].startswith("#")]


def names(rows):
    return {r["name"].lower() for r in rows}


def is_emerging(r):
    return r.get("emerging", "").lower() in ("yes", "true", "1")


def lineup_text(rows):
    active = [r for r in rows if r["status"] in ACTIVE]
    if not active:
        return "nobody yet"
    return "; ".join(f"{r['name']} ({r['status'].lower()}, {r['pathway'] or 'path unknown'}, "
                     f"{r['field'] or 'field unknown'})" for r in active)


def coverage(rows, goals):
    active = [r for r in rows if r["status"] in ACTIVE]
    out = []
    for path, target in (goals.get("pathway_targets") or {}).items():
        have = sum(1 for r in active if r["pathway"] == path)
        out.append({"pathway": path, "have": have, "target": target})
    share = (sum(1 for r in active if is_emerging(r)) / len(active)) if active else 0.0
    return out, share


def parse_date(text):
    try:
        return datetime.date.fromisoformat(text)
    except (TypeError, ValueError):
        return None


def followups(rows, today, days=7):
    """Invited more than `days` ago with no reply: due for one polite follow-up."""
    due = []
    for r in rows:
        sent = parse_date(r["invited_on"])
        if r["status"] == "Invited" and sent and not r["replied_on"] and (today - sent).days >= days:
            due.append({**r, "days_waiting": (today - sent).days})
    return due


def forecast(rows, target_total, default_rate=0.25):
    """How many more invitations to send, given the acceptance rate so far."""
    confirmed = sum(1 for r in rows if r["status"] == "Confirmed")
    declined = sum(1 for r in rows if r["status"] == "Declined")
    pending = sum(1 for r in rows if r["status"] == "Invited")
    decided = confirmed + declined
    rate = confirmed / decided if decided >= 3 and confirmed else default_rate
    open_slots = max(target_total - confirmed, 0)
    needed = max(math.ceil(open_slots / rate) - pending, 0) if open_slots else 0
    return {"confirmed": confirmed, "declined": declined, "pending": pending, "open_slots": open_slots,
            "rate": rate, "rate_is_assumed": not (decided >= 3 and confirmed), "invites_needed": needed,
            "scheduling_declines": sum(1 for r in rows if r["status"] == "Declined"
                                       and "schedul" in r["decline_reason"].lower())}
