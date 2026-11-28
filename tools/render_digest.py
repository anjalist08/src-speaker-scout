"""Renders a digest (digests/*.md) as a GitHub-style page and screenshots it for the poster and README.

    python tools/render_digest.py digests/2026-11-28.md            # names as [Person A], [Person B]... (default)
    python tools/render_digest.py digests/2026-11-28.md --no-redact
    python tools/render_digest.py digests/2026-11-28-2.md --width 520 --people 2   # the poster image

Writes docs/poster/digest-glance.png (the "At a glance" list) and docs/poster/digest-card.png (the first
candidate's details). By default each candidate's name becomes [Person A], [Person B], ... and links are removed:
the people in a digest have not been contacted and have not agreed to appear on a public poster (BUILD_LOG.md
entries 28 and 31; the owner chose labels over blurring).
Needs `pip install markdown` and Node with Playwright (preinstalled in the cloud environment).
"""
import argparse
import json
import pathlib
import re
import subprocess
import tempfile

import markdown

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "poster"

CSS = """
body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "Noto Sans", Helvetica, Arial, sans-serif;
       font-size: 15px; line-height: 1.5; color: #1f2328; background: #fff; margin: 0; }
.issue { width: WIDTHpx; margin: 0 auto; padding: 18px 24px; }
.bar { display: flex; align-items: center; gap: 10px; border-bottom: 1px solid #d1d9e0; padding-bottom: 10px;
       margin-bottom: 14px; }
.bar h1 { font-size: 24px; font-weight: 400; margin: 0; } .bar .num { color: #59636e; font-weight: 300; }
.state { background: #1f883d; color: #fff; border-radius: 2em; padding: 4px 12px; font-size: 13px; font-weight: 600; }
.meta { color: #59636e; font-size: 13px; }
.box { border: 1px solid #d1d9e0; border-radius: 6px; }
.box .head { background: #f6f8fa; border-bottom: 1px solid #d1d9e0; padding: 8px 14px; font-size: 13px; color: #59636e; }
.box .head b { color: #1f2328; }
.md { padding: 14px 18px; }
.md h1 { font-size: 22px; border-bottom: 1px solid #d1d9e0; padding-bottom: .3em; margin-top: 0; }
.md h2 { font-size: 19px; border-bottom: 1px solid #d1d9e0; padding-bottom: .3em; }
.md h3 { font-size: 16px; }
.md table { border-collapse: collapse; margin: 8px 0; } .md td, .md th { border: 1px solid #d1d9e0; padding: 4px 12px; }
.md th { background: #f6f8fa; } .md tr:nth-child(2n) td { background: #f6f8fa; }
.md blockquote { border-left: .25em solid #d1d9e0; color: #59636e; margin: 0; padding: 0 1em; }
.md a { color: #0969da; text-decoration: none; }
.md details { margin: 6px 0; } .md summary { cursor: pointer; color: #0969da; }
.md code { background: #eff1f3; border-radius: 4px; padding: .1em .3em; font-size: 85%; }
"""


def to_html(md_text, redact):
    md_text = md_text.replace("<details>", '<details open markdown="1">')
    body = markdown.markdown(md_text, extensions=["tables", "md_in_html", "sane_lists"])
    if redact:
        # each candidate becomes [Person A], [Person B], ... in digest order; every mention of their full name or a
        # part of it (e.g. "Dr. Black") is replaced in the page text, never inside tags; links are removed
        order = re.findall(r"^\d+\. \*\*([^*]+)\*\*", md_text, re.M) or re.findall(r"^### \d+\. ([^:\n]+):", md_text, re.M)
        label, names = {}, list(dict.fromkeys(n.strip() for n in order))
        for i, n in enumerate(names):
            tag = f"[Person {chr(65 + i)}]"
            label.setdefault(n, tag)
        for i, n in enumerate(names):  # parts after full names, so a shared surname goes to the first person only
            for w in n.split():
                if len(w) > 2 and w[0].isupper():
                    label.setdefault(w.strip(".,"), f"[Person {chr(65 + i)}]")
        if label:
            pat = re.compile(r"(?<![\w-])(" + "|".join(re.escape(w) for w in sorted(label, key=len, reverse=True))
                             + r")(?:'s)?(?![\w-])")
            sub = lambda m: label[m.group(1)] + ("'s" if m.group(0).endswith("'s") else "")
            pieces = re.split(r"(<[^>]+>)", body)  # tags at odd positions, text at even positions
            body = "".join(x if i % 2 else pat.sub(sub, x) for i, x in enumerate(pieces))
        body = re.sub(r"(<strong>bio page:</strong> )(https?://\S+?)(?=\s|<|\()", r"\1[link removed]", body)
        body = re.sub(r"<a [^>]*>.*?</a>", "[link removed]", body)
    title = re.search(r"^# (.+)$", md_text, re.M)
    return (f"<!doctype html><html><head><meta charset='utf-8'><style>{CSS}</style></head><body><div class='issue'>"
            f"<div class='bar'><h1>{title.group(1) if title else 'Speaker digest'} <span class='num'>#issue</span></h1></div>"
            "<div class='bar'><span class='state'>Open</span><span class='meta'><b>github-actions</b> opened this issue"
            " · assigned to the committee member · label speaker-digest</span></div>"
            f"<div class='box'><div class='head'><b>github-actions</b> commented</div><div class='md'>{body}</div></div>"
            "</div></body></html>")


SHOT_JS = r"""
const { chromium } = require('playwright');
(async () => {
  const [html, glance, card, people] = process.argv.slice(2);
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: VIEWPORT, height: 900 }, deviceScaleFactor: 2 });
  await page.goto('file://' + html);
  const box = await page.evaluate((people) => {
    const md = document.querySelector('.md').getBoundingClientRect();
    const hs = [...document.querySelectorAll('.md h2, .md h3')];
    const y = t => { const h = hs.find(e => e.textContent.trim().startsWith(t)); return h ? h.getBoundingClientRect().top + window.scrollY : null; };
    const h3s = hs.filter(e => e.tagName === 'H3');
    const after = h3s.length > 1 ? h3s[1].getBoundingClientRect().top + window.scrollY
                                 : (y('Follow-ups') || document.body.scrollHeight);
    const ol = [...document.querySelectorAll('.md h2')].find(e => e.textContent.trim().startsWith('At a glance'))?.nextElementSibling;
    const lis = ol ? [...ol.querySelectorAll(':scope > li')] : [];
    const n = parseInt(people || '0');
    const cut = n && lis.length > n ? lis[n].getBoundingClientRect().top + window.scrollY + 8 : null;
    return { x: md.left - 25, w: md.width + 50, details: cut || y('Details'), glance: y('At a glance'), card0: h3s.length ? h3s[0].getBoundingClientRect().top + window.scrollY : null, card1: after };
  }, people);
  const g0 = box.glance ? box.glance - 8 : 0;
  await page.screenshot({ path: glance, fullPage: true, clip: { x: box.x, y: g0, width: box.w, height: (box.details || 900) - 4 - g0 } });
  if (box.card0) await page.screenshot({ path: card, fullPage: true, clip: { x: box.x, y: box.card0 - 8, width: box.w, height: Math.min(box.card1 - box.card0, 2400) } });
  await browser.close();
})();
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("digest")
    ap.add_argument("--no-redact", action="store_true")
    ap.add_argument("--width", type=int, default=980, help="page width in CSS px; narrower = larger text in the image")
    ap.add_argument("--people", type=int, default=0, help="show only the first N people in the glance image")
    a = ap.parse_args()
    html = to_html(pathlib.Path(a.digest).read_text(), not a.no_redact).replace("WIDTHpx", f"{a.width}px")
    with tempfile.TemporaryDirectory() as d:
        page, js = pathlib.Path(d) / "digest.html", pathlib.Path(d) / "shot.js"
        page.write_text(html)
        js.write_text(SHOT_JS.replace("VIEWPORT", str(a.width + 50)))
        glance, card = OUT / "digest-glance.png", OUT / "digest-card.png"
        subprocess.run(["node", str(js), str(page), str(glance), str(card), str(a.people)], check=True)
    print(json.dumps({"glance": str(glance), "card": str(card)}))


if __name__ == "__main__":
    main()
