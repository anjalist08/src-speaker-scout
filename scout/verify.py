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
    return bool(name) and norm(name) in norm(page)
