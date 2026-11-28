"""Model B (another vendor) decides whether each real quote actually supports its claim."""
import json

SYSTEM = (
    "You check whether a quote from a web page supports a claim about a person. "
    "Judge only from the quote, not outside knowledge. Reply with one JSON object only."
)


def judge(llm, claims):
    """claims: [{id, claim, quote}] -> {id: (label, why)}; label is supported, partial or unsupported."""
    if not claims:
        return {}
    items = [{"id": c["id"], "claim": c["claim"], "quote": c["quote"]} for c in claims]
    user = (
        'For each item give a label: "supported" if the quote clearly states the claim, '
        '"partial" if it suggests the claim but the claim adds or changes something (a date, title, '
        'number or organisation), "unsupported" otherwise. '
        'Return {"labels": [{"id": 0, "label": "supported", "why": "short reason"}]}.\n'
        + json.dumps(items, ensure_ascii=False)
    )
    data = llm.json("judge", SYSTEM, user, max_tokens=1500)
    out = {}
    for row in data.get("labels") or []:
        if isinstance(row, dict) and "id" in row:
            label = row.get("label", "unsupported")
            out[int(row["id"])] = (label if label in ("supported", "partial", "unsupported") else "unsupported",
                                   str(row.get("why", "")))
    return out
