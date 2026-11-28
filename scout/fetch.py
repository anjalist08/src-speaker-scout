"""Downloads public pages politely: robots.txt, a clear user agent, a delay, no social networks."""
import datetime
import hashlib
import html
import pathlib
import re
import time
import urllib.parse
import urllib.robotparser

import httpx

UA = ("SRCSpeakerScout/0.1 (+https://github.com/anjalist08/src-speaker-scout; student conference project; "
      "every result is reviewed by a person)")
BLOCKED_DOMAINS = ("linkedin.com", "facebook.com", "instagram.com", "x.com", "twitter.com",
                   "tiktok.com", "youtube.com", "reddit.com")
MAX_CHARS = 30000


def blocked(url: str) -> bool:
    host = urllib.parse.urlparse(url).netloc.lower()
    return any(host == d or host.endswith("." + d) for d in BLOCKED_DOMAINS)


def _heading(raw: str) -> str:
    """The <title> and first <h1>: content extractors often drop them, but that is where the name usually is."""
    parts = []
    for tag in ("title", "h1"):
        m = re.search(rf"(?is)<{tag}[^>]*>(.*?)</{tag}>", raw)
        if m:
            parts.append(html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", m.group(1)))).strip())
    return "\n".join(p for p in parts if p)


def html_to_text(raw: str) -> str:
    head = _heading(raw)
    body = _body_text(raw)
    return f"{head}\n{body}" if head and head not in body[:300] else body


def plain_text(raw: str) -> str:
    """Every visible word, without the main-content filtering (directory lists often get filtered out)."""
    raw = re.sub(r"(?is)<(script|style|noscript).*?</\1>", " ", raw)
    return html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", raw))).strip()


def _body_text(raw: str) -> str:
    try:
        import trafilatura

        text = trafilatura.extract(raw, include_links=False, include_tables=True)
        if text:
            return text
    except Exception:
        pass
    raw = re.sub(r"(?is)<(script|style|noscript).*?</\1>", " ", raw)
    return html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", raw))).strip()


def extract_links(raw: str, base: str):
    links = []
    for href, label in re.findall(r'(?is)<a\s[^>]*href=["\']([^"\'#]+)["\'][^>]*>(.*?)</a>', raw):
        label = html.unescape(re.sub(r"<[^>]+>", " ", label))
        label = re.sub(r"\s+", " ", label).strip()
        links.append((label, urllib.parse.urljoin(base, href.strip())))
    return links


class Fetcher:
    def __init__(self, delay=1.5, client=None):
        self.delay = delay
        self.client = client or httpx.Client(headers={"User-Agent": UA}, timeout=20, follow_redirects=True)
        self._robots = {}
        self._last = 0.0

    def allowed(self, url) -> bool:
        parts = urllib.parse.urlparse(url)
        base = f"{parts.scheme}://{parts.netloc}"
        if base not in self._robots:
            rp = urllib.robotparser.RobotFileParser()
            try:
                r = self.client.get(base + "/robots.txt")
                rp.parse(r.text.splitlines() if r.status_code == 200 else [])
            except Exception:
                rp.parse([])
            self._robots[base] = rp
        return self._robots[base].can_fetch(UA, url)

    def get(self, url):
        """Returns {url, text, links, fetched_at, hash} or None when skipped or failed."""
        if url.startswith("file:"):  # local fixtures for tests and evaluation
            raw = pathlib.Path(url[5:]).read_text()
        else:
            if blocked(url) or not self.allowed(url):
                return None
            wait = self.delay - (time.time() - self._last)
            if wait > 0:
                time.sleep(wait)
            self._last = time.time()
            try:
                r = self.client.get(url)
            except Exception:
                return None
            if r.status_code != 200 or "html" not in r.headers.get("content-type", "html"):
                return None
            raw = r.text
        text = html_to_text(raw)[:MAX_CHARS]
        return {
            "url": url,
            "text": text,
            "full_text": plain_text(raw)[:MAX_CHARS * 2],
            "links": extract_links(raw, url),
            "fetched_at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
            "hash": hashlib.sha256(text.encode()).hexdigest()[:16],
        }


def has_wikipedia(name, client=None):
    """Rough visibility signal: does an English Wikipedia article with this exact name exist?
    Returns None if the check fails. Same-name people make this imperfect; the digest says so."""
    client = client or httpx.Client(headers={"User-Agent": UA}, timeout=10)
    title = urllib.parse.quote(name.strip().replace(" ", "_"))
    try:
        r = client.get(f"https://en.wikipedia.org/api/rest_v1/page/summary/{title}")
    except Exception:
        return None
    if r.status_code == 404:
        return False
    if r.status_code != 200:
        return None
    return r.json().get("type") != "disambiguation"
