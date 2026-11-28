"""The quote check is plain code, so a page or a model cannot argue its way past it."""
import re
import unicodedata

from rapidfuzz import fuzz


def norm(text: str) -> str:
    text = unicodedata.normalize("NFKC", text).lower()
    text = text.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    text = text.replace("–", "-").replace("—", "-")
    return re.sub(r"\s+", " ", text).strip()


def quote_found(quote: str, page: str) -> bool:
    q, p = norm(quote), norm(page)
    if len(q.split()) < 4:
        return False  # too short to prove anything
    if q in p:
        return True
    return len(q) >= 25 and fuzz.partial_ratio(q, p) >= 96  # tolerates tiny punctuation differences


def name_on_page(name: str, page: str) -> bool:
    """The name must really be on the page. Accepts the exact name, or every part of it (2+ letters; middle
    initials may be missing) as whole words within a short span, so "Law, Debra" matches "Debra Law"
    (directory pages often list surname first). An invented name still fails."""
    if not name:
        return False
    n, p = norm(name), norm(page)
    if n in p:
        return True
    parts = [w.strip(".,") for w in n.split() if len(w.strip(".,")) > 1]
    if len(parts) < 2:
        return False
    for m in re.finditer(r"\b" + re.escape(parts[-1]) + r"\b", p):  # each place the surname appears
        window = p[max(0, m.start() - 40): m.end() + 40]
        if all(re.search(r"\b" + re.escape(w) + r"\b", window) for w in parts):
            return True
    return False
