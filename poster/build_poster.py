"""Builds the showcase poster (36 x 24 in) from course Template A and the experiment results.

    python poster/build_poster.py            -> docs/poster/src-speaker-scout-poster.pptx
    python poster/build_poster.py --render   -> also the PDF for printing and poster-preview.jpg

Numbers are read from eval/results/*.json, so re-running after new experiments updates the poster.
Anything not measured yet is shown as an orange TODO box, never as an invented number.
"""
import copy
import json
import pathlib

import yaml

from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_LEGEND_POSITION
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

ROOT = pathlib.Path(__file__).resolve().parent.parent
TEMPLATE = ROOT / "docs" / "poster" / "template-a-alice-kim.pptx"
OUT = ROOT / "docs" / "poster" / "src-speaker-scout-poster.pptx"
RES = ROOT / "eval" / "results"

RED = RGBColor(0x8C, 0x15, 0x15)      # Stanford cardinal (template)
INK = RGBColor(0x22, 0x22, 0x22)
GRAY = RGBColor(0x53, 0x56, 0x5A)     # code steps
GREEN = RGBColor(0x17, 0x5E, 0x54)    # Model A (Anthropic)
TEAL = RGBColor(0x00, 0x6B, 0x81)     # Model B (OpenAI)
TINT = RGBColor(0xF4, 0xF1, 0xEE)     # light panel
TODO_FILL = RGBColor(0xFF, 0xF1, 0xE0)
TODO_INK = RGBColor(0xB3, 0x4A, 0x00)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
FONT = "Arial"
# Type scale (owner: readable, not oversized; explain enough to stand alone): headers 36, body 16-18, tables 13-15, captions 14.
H_SIZE, BODY, SMALL, TABLE, CAPTION = 36, 18, 18, 15, 14

COL = {1: (0.12, 9.60), 2: (9.85, 15.80), 3: (25.78, 10.05)}  # template column x and width (in)


def load(name):
    p = RES / f"{name}.json"
    return json.loads(p.read_text()) if p.exists() else None


# ------------------------------------------------------------------ drawing helpers
def _bullet(paragraph, on=True, level=0):
    pPr = paragraph._p.get_or_add_pPr()
    for tag in ("a:buNone", "a:buChar", "a:buAutoNum"):
        for el in pPr.findall(qn(tag)):
            pPr.remove(el)
    if on:
        pPr.set("marL", str(int(Inches(0.28 + 0.3 * level))))
        pPr.set("indent", str(int(-Inches(0.24))))
        bu = pPr.makeelement(qn("a:buChar"), {"char": "•"})
        pPr.append(bu)
    else:
        pPr.set("marL", "0")
        pPr.set("indent", "0")
        pPr.append(pPr.makeelement(qn("a:buNone"), {}))


def text(slide, x, y, w, h, paras, size=20, anchor=MSO_ANCHOR.TOP, fill=None, name=None):
    """paras: list of items; an item is a str, or a list of runs, or a dict
    {runs|text, bullet, level, size, bold, color, align, space}. A run is (text, {bold, color, italic, size})."""
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    if name:
        box.name = name
    if fill is not None:
        box.fill.solid()
        box.fill.fore_color.rgb = fill
    tf = box.text_frame
    tf.word_wrap = True
    tf.auto_size = MSO_AUTO_SIZE.NONE
    tf.vertical_anchor = anchor
    for side in ("margin_left", "margin_right"):
        setattr(tf, side, Inches(0.12))
    tf.margin_top = tf.margin_bottom = Inches(0.06)
    first = True
    for item in paras:
        if not isinstance(item, dict):
            item = {"runs": item} if isinstance(item, list) else {"text": item}
        p = tf.paragraphs[0] if first else tf.add_paragraph()
        first = False
        runs = item.get("runs") or [(item.get("text", ""), {})]
        for t, o in runs:
            r = p.add_run()
            r.text = t
            f = r.font
            f.name = FONT
            f.size = Pt(o.get("size", item.get("size", size)))
            f.bold = o.get("bold", item.get("bold", False))
            f.italic = o.get("italic", False)
            f.color.rgb = o.get("color", item.get("color", INK))
        p.alignment = item.get("align", PP_ALIGN.LEFT)
        p.space_after = Pt(item.get("space", 6))
        _bullet(p, item.get("bullet", False), item.get("level", 0))
    return box


def header(slide, x, y, w, label, h=0.73):
    shp = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    shp.fill.solid()
    shp.fill.fore_color.rgb = RED
    shp.line.fill.background()
    shp.shadow.inherit = False
    tf = shp.text_frame
    tf.margin_top = tf.margin_bottom = Inches(0.02)
    p = tf.paragraphs[0]
    r = p.add_run()
    r.text = label
    r.font.size, r.font.bold, r.font.name = Pt(H_SIZE), True, FONT
    r.font.color.rgb = WHITE
    p.alignment = PP_ALIGN.CENTER
    shp.name = f"Header: {label}"
    return shp


def subheader(slide, x, y, w, label, size=26):
    return text(slide, x, y, w, 0.55, [{"text": label, "bold": True, "size": size, "color": RED}])


def todo(slide, x, y, w, h, msg, size=18):
    box = text(slide, x, y, w, h, [{"runs": [("TODO: ", {"bold": True, "color": TODO_INK}), (msg, {"color": TODO_INK})]}],
               size=size, anchor=MSO_ANCHOR.MIDDLE, fill=TODO_FILL, name="TODO")
    box.line.color.rgb = TODO_INK
    box.line.dash_style = 4  # dash
    return box


def step(slide, x, y, w, h, label, sub, color):
    shp = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    shp.adjustments[0] = 0.18
    shp.fill.solid()
    shp.fill.fore_color.rgb = color
    shp.line.fill.background()
    shp.shadow.inherit = False
    tf = shp.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(0.05)
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = label
    r.font.size, r.font.bold, r.font.name, r.font.color.rgb = Pt(19), True, FONT, WHITE
    if sub:
        p2 = tf.add_paragraph()
        p2.alignment = PP_ALIGN.CENTER
        r2 = p2.add_run()
        r2.text = sub
        r2.font.size, r2.font.name, r2.font.color.rgb = Pt(14), FONT, WHITE
    shp.name = f"Step: {label}"
    return shp


def card(slide, x, y, w, h, title, sub, fill, ink=WHITE, title_size=15, sub_size=11, border=None):
    """A rounded tool card: bold name and a one-line role."""
    shp = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    shp.adjustments[0] = 0.12
    shp.fill.solid()
    shp.fill.fore_color.rgb = fill
    if border is None:
        shp.line.fill.background()
    else:
        shp.line.color.rgb = border
        shp.line.width = Pt(1.5)
    shp.shadow.inherit = False
    tf = shp.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(0.08)
    tf.margin_top = tf.margin_bottom = Inches(0.04)
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    lines = [(t, title_size, True) for t in title.split("\n")] + [(t, sub_size, False) for t in (sub or "").split("\n") if t]
    for i, (t, size, bold) in enumerate(lines):  # one centred paragraph per line (a forced break mis-centres)
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = PP_ALIGN.CENTER
        r = p.add_run()
        r.text = t
        r.font.size, r.font.bold, r.font.name, r.font.color.rgb = Pt(size), bold, FONT, ink
    shp.name = f"Tool: {title.replace(chr(10), ' ')}"
    return shp


def line(slide, x1, y1, x2, y2, color=GRAY, width=2.25):
    c = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    c.line.color.rgb = color
    c.line.width = Pt(width)
    return c


def arrow(slide, x1, y1, x2, y2):
    c = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    c.line.color.rgb = GRAY
    c.line.width = Pt(3)
    ln = c.line._get_or_add_ln()
    ln.append(ln.makeelement(qn("a:tailEnd"), {"type": "triangle", "w": "med", "len": "med"}))
    return c


def table(slide, x, y, w, rows, col_w, size=15, header_fill=GRAY, row_h=0.42):
    shape = slide.shapes.add_table(len(rows), len(rows[0]), Inches(x), Inches(y), Inches(w), Inches(row_h * len(rows)))
    tbl = shape.table
    for j, cw in enumerate(col_w):
        tbl.columns[j].width = Inches(cw)
    for i, row in enumerate(rows):
        for j, val in enumerate(row):
            cell = tbl.cell(i, j)
            cell.margin_left = cell.margin_right = Inches(0.06)
            cell.margin_top = cell.margin_bottom = Inches(0.03)
            tf = cell.text_frame
            tf.word_wrap = True
            p = tf.paragraphs[0]
            p.text = ""
            r = p.add_run()
            r.text = str(val)
            r.font.size, r.font.name = Pt(size), FONT
            r.font.bold = i == 0
            r.font.color.rgb = WHITE if i == 0 else INK
            cell.fill.solid()
            cell.fill.fore_color.rgb = header_fill if i == 0 else (TINT if i % 2 else WHITE)
    return shape


def stat(slide, x, y, w, big, label, color=RED, label_size=18):
    text(slide, x, y, w, 1.05, [{"text": big, "bold": True, "size": 64, "color": color, "align": PP_ALIGN.CENTER, "space": 0}])
    text(slide, x, y + 1.05, w, 1.0, [{"text": label, "size": label_size, "align": PP_ALIGN.CENTER, "space": 0}])


# ------------------------------------------------------------------ build
def build():
    prs = Presentation(TEMPLATE)
    s = prs.slides[0]
    keep = {"Google Shape;54;p13", "Google Shape;55;p13", "Google Shape;57;p13"}  # title bar, title, seal
    for shp in list(s.shapes):
        if shp.name not in keep:
            shp._element.getparent().remove(shp._element)

    # Title (edit runs in place to keep the template's formatting): a short name, a one-line tagline, the author
    title = next(sh for sh in s.shapes if sh.name == "Google Shape;55;p13")
    paras = title.text_frame.paragraphs
    paras[0].runs[0].text = "SRC Speaker Scout"
    for r in paras[0].runs[1:]:
        r.text = ""
    paras[0].runs[0].font.size = Pt(62)
    runs = paras[1].runs
    runs[0].text = "Anjali Sharma-Tiwari"
    runs[1].text = " \u2014 Stanford University / CS193T Final Project, Autumn 2026"
    for r in runs[2:]:
        r.text = ""
    for r in runs[:2]:
        r.font.size = Pt(27)
    tag = copy.deepcopy(paras[1]._p)          # tagline paragraph between the name and the author line
    paras[0]._p.addnext(tag)
    tag_p = title.text_frame.paragraphs[1]
    for i, r in enumerate(tag_p.runs):
        r.text = ("An AI agent that finds conference speakers with varied career journeys, and checks every fact"
                  if i == 0 else "")
        r.font.size = Pt(32)
        r.font.bold = False
        r.font.italic = False
    title.text_frame.word_wrap = True
    title.text_frame.margin_top = title.text_frame.margin_bottom = Inches(0.02)
    title.text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE
    for para in title.text_frame.paragraphs:
        para.space_before = para.space_after = Pt(0)
        para.line_spacing = 1.0

    n_tests = sum(t.read_text().count("\ndef test_") for t in (ROOT / "tests").glob("test_*.py"))
    e7 = load("e7_timing")
    e1, ja, e3, e4, e5, e2, e6, e8 = (load(n) for n in
                                     ("e1_checks", "judge_alone", "e3_pathways", "e4_injection", "e5_checker",
                                      "e2_models", "e6_sources", "e8_harvest"))

    # ============================ COLUMN 1: CONTEXT ============================
    x, w = COL[1]
    header(s, x, 2.51, w, "The Problem")
    text(s, x, 3.28, w, 3.3, [
        {"runs": [("Who: ", {"bold": True}), ("the student committee that picks speakers for the Stanford Research "
                                             "Conference (SRC, April 2027), for undergraduate researchers.", {})], "space": 4},
        {"runs": [("Need: ", {"bold": True}), ("speakers whose careers show many routes through research (industry to "
                                              "academia and back, founders, people who left school, big pivots), not "
                                              "only famous names.", {})], "space": 4},
        {"runs": [("Setting: ", {"bold": True}), ("since 2023 SRC has centred \u201cthe people behind the research\u201d, "
                                                "so a speaker's journey matters more than their field.", {})], "space": 4},
        {"runs": [("Why it is hard: ", {"bold": True}), ("about an hour of reading per person, and asking an AI for "
                                                        "names returns the already famous", {}),
                  (f" ({e6['model']['wikipedia_yes']} of {e6['model']['total']} on Wikipedia, E6)." if e6 else ".", {})]},
    ], size=17)
    text(s, x + 0.1, 6.32, w - 0.2, 1.22, [
        {"runs": [("Why AI: ", {"bold": True, "color": RED}),
                  ("turning long, messy bios into short, quoted, comparable facts is reading work AI does fast. ", {}),
                  ("What it cannot do: ", {"bold": True, "color": RED}),
                  ("judge who is a good speaker, know availability or fees, or see people with no web page. A person "
                   "decides and sends.", {})], "size": 15}], fill=TINT, anchor=MSO_ANCHOR.MIDDLE, name="Why AI")
    qfile = ROOT / "docs" / "poster" / "quotes.yaml"
    q = yaml.safe_load(qfile.read_text()) if qfile.exists() else None
    if q and q.get("quotes"):
        paras = [{"text": q.get("heading", "Quotes"), "bold": True, "size": 16, "color": RED, "space": 2}]
        paras += [{"runs": [(f"“{t.strip().strip(chr(34))}”", {"italic": True})], "size": 15, "space": 3}
                  for t in q["quotes"]]
        paras.append({"text": f"— {q.get('attribution', '')}", "size": CAPTION, "color": GRAY, "space": 0})
        text(s, x + 0.1, 7.62, w - 0.2, 2.1, paras, fill=TINT, anchor=MSO_ANCHOR.MIDDLE, name="Quotes")

    header(s, x, 9.85, w, "The Solution: A Daily Speaker Digest")
    text(s, x, 10.62, w, 2.45, [
        {"text": "Every day at 3pm a GitHub issue (the “digest”) is assigned to a committee member, who is "
                 "emailed. It lists up to 5 new people:", "space": 3},
        {"text": "an “At a glance” line each: role, journey, location, sector, visibility, career path",
         "bullet": True, "size": SMALL - 1, "space": 2},
        {"text": "details: a journey timeline, facts with the exact quote behind each (checked by code and by a "
                 "\u201cjudge\u201d, a second AI from another company), fit reasons",
         "bullet": True, "size": SMALL - 1, "space": 2},
        {"text": "a draft invitation, with any flags from the checker", "bullet": True, "size": SMALL - 1, "space": 2},
    ], size=SMALL)
    shot = ROOT / "docs" / "poster" / "digest-glance.png"
    y_cap = 16.35
    if shot.exists():
        from PIL import Image
        iw, ih = Image.open(shot).size
        pw = w - 0.2
        ph = pw * ih / iw
        pic = s.shapes.add_picture(str(shot), Inches(x + 0.1), Inches(12.85), Inches(pw), Inches(ph))
        pic.line.color.rgb = GRAY
        pic.name = "Digest screenshot"
        y_cap = 12.87 + ph
    cap = [{"runs": [("How to read it: ", {"bold": True}),
                     ("name and role; the career journey in italics; then location · sector · visibility "
                      "· career path. Names are replaced with [Person A]...: these people have not been contacted.",
                      {})], "size": CAPTION, "color": GRAY, "space": 2}]
    live = load("live_digests")
    if live and live.get("candidates"):
        lg, tier = live["location_group"], live["tier"]
        cap.append({"text": f"Live so far: {live['candidates']} people in {len(live['digests'])} digests; "
                            f"{tier.get('established', 0)} established, {tier.get('emerging', 0)} emerging, "
                            f"{tier.get('well-known', 0)} well-known; Bay Area {lg.get('Bay Area', 0)}, rest of CA "
                            f"{lg.get('In state', 0)}, other states {lg.get('Out of state', 0)}, abroad "
                            f"{lg.get('Out of country', 0)}, not stated {lg.get('Unknown', 0)}"
                            + ("; sectors: " + ", ".join(f"{k} {v}" for k, v in live.get("sector", {}).items() if k != "unknown")
                               if live.get("sector") else "") + ".",
                    "size": CAPTION, "color": GRAY})
    text(s, x + 0.05, y_cap, w - 0.1, 1.0, cap)

    y_ch = y_cap + 1.3
    header(s, x, y_ch, w, "Impact")
    text(s, x, y_ch + 0.78, w, 23.95 - y_ch - 0.78, [
        {"runs": [("From ", {}), ("chasing a few famous names", {"bold": True}),
                  (" to a recorded, checkable process with stated goals: one speaker per career path, a third emerging "
                   "speakers.", {})], "space": 4},
        {"runs": [("Turnover: ", {"bold": True}), ("the committee changes yearly; a sourced speaker record carries the "
                                                 "work forward.", {})], "space": 4},
        {"runs": [("Setting: ", {"bold": True}), ("Stanford's Office of Student Engagement (OSE) approves events first, "
                                                "so drafts never promise money, dates, rooms or travel.", {})], "space": 4},
        {"runs": [("Risk: ", {"bold": True}), ("trusting a list over relationships, so nominations stay the first "
                                             "source and a person sends every email.", {})], "space": 4},
        {"runs": [("So far: ", {"bold": True, "color": RED}),
                  (f"vetting took {e7['minutes_per_person_by_hand']:g} min per speaker by hand vs "
                   f"{e7['minutes_per_person_with_digest']:g} with the digest (E7)" if e7 else "", {}),
                  (f"; {len(live['digests'])} live digests suggested {live['candidates']} people, "
                   f"{live['tier'].get('established', 0)} of them established but not famous." if live and live.get("candidates") else ".", {})]},
    ], size=20)

    # ============================ COLUMN 2: TECHNICAL ============================
    x, w = COL[2]
    header(s, x, 2.51, w, "How It Works: A Multi-Agent Workflow")
    bw, bh, gap, y1 = 2.27, 1.25, 0.34, 3.38
    xs = [x + 0.2 + i * (bw + gap) for i in range(6)]
    row1 = [("1 Discover", "nominations, directories, journey x field search", GRAY),
            ("2 Fetch", "robots.txt; never social networks", GRAY),
            ("3 Extract", "Model A: facts + exact quotes", GREEN),
            ("4 Quote check", "code: is the quote on the page?", GRAY),
            ("5 Judge", "Model B: does the quote support it?", TEAL),
            ("6 Career path", "fixed rules", GRAY)]
    for i, (a, b, c) in enumerate(row1):
        step(s, xs[i], y1, bw, bh, a, b, c)
        if i < 5:
            arrow(s, xs[i] + bw, y1 + bh / 2, xs[i + 1], y1 + bh / 2)
    y2 = y1 + bh + 0.45
    row2 = [("7 Visibility", "Wikipedia, citations, ORCID; location", GRAY),
            ("8 Fit", "rules vs lineup, with reasons", GRAY),
            ("9 Draft", "Model A: journey, profile, invitation", GREEN),
            ("10 Checker", "code rules + Model B", TEAL),
            ("11 Digest", "GitHub issue + email", GRAY),
            ("12 Person", "reviews, edits, sends", RED)]
    for i, (a, b, c) in enumerate(row2):
        step(s, xs[5 - i], y2, bw, bh, a, b, c)
        if i < 5:
            arrow(s, xs[5 - i], y2 + bh / 2, xs[4 - i] + bw, y2 + bh / 2)
    arrow(s, xs[5] + bw / 2, y1 + bh, xs[5] + bw / 2, y2)
    text(s, x + 0.1, y2 + bh + 0.06, w - 0.2, 0.45, [{"runs": [
        ("Model A ", {"bold": True, "color": GREEN}), ("Claude Haiku 5.5 (Anthropic)    ", {}),
        ("Model B ", {"bold": True, "color": TEAL}), ("GPT-6 Luna (OpenAI)    ", {}),
        ("Gray ", {"bold": True, "color": GRAY}), ("plain code, no AI    ", {}),
        ("Red ", {"bold": True, "color": RED}), ("a person", {})], "size": 15}])
    text(s, x, y2 + bh + 0.48, w, 1.1, [
        {"runs": [("How a fact is checked: ", {"bold": True}),
                  ("Model A reads a person's public bio page and lists facts, each with the exact sentence it came "
                   "from. Plain code confirms that sentence is really on the page, and Model B, from a different company, "
                   "confirms it supports the fact. Only then does a fact reach the committee. Why both: an AI cannot "
                   "reliably catch its own inventions, and code cannot be talked out of a check.", {})], "size": 16},
    ])
    e7 = load("e7_timing")
    if e7:
        text(s, x + 0.1, 8.0, w - 0.2, 0.58, [
            {"runs": [("E7, does it save time?  ", {"bold": True}),
                      (f"{e7['minutes_per_person_by_hand']:g} min", {"bold": True}), (" per speaker by hand vs ", {}),
                      (f"{e7['minutes_per_person_with_digest']:g} min with the digest", {"bold": True, "color": RED})],
             "size": 21, "align": PP_ALIGN.CENTER, "space": 0}],
            fill=TINT, anchor=MSO_ANCHOR.MIDDLE)
    subheader(s, x + 0.1, 8.68, w, "Tools Used", size=21)
    SLATE, HUB, PURPLE, LIGHT = (RGBColor(0x34, 0x41, 0x55), RGBColor(0x3A, 0x3A, 0x3A),
                                 RGBColor(0x5B, 0x4B, 0x8A), RGBColor(0xD9, 0xD4, 0xCC))
    X0, top, cy = x + 0.15, 9.12, 9.47          # group labels at `top`, cards from `cy`
    gw = [3.2, 6.5, 2.75, 2.75]                 # group widths; 0.1 in gaps
    gx = [X0]
    for g in gw[:-1]:
        gx.append(gx[-1] + g + 0.1)
    labels = ["BUILD AND RUN", "AI MODELS, ALL THROUGH ONE HOPSCOTCH API KEY", "SEARCH AND DATA", "CODE AND OUTPUT"]
    for gxi, g, lab in zip(gx, gw, labels):
        text(s, gxi, top, g, 0.35, [{"text": lab, "bold": True, "size": 12, "color": GRAY, "align": PP_ALIGN.CENTER}])
    h2 = 1.42                                   # two stacked cards per side group
    card(s, gx[0], cy, gw[0], h2, "Claude Code", "vibe coding: wrote most of the code from my plan; every change a pull request", SLATE)
    card(s, gx[0], cy + h2 + 0.14, gw[0], h2, "GitHub Actions", "runs the agent daily at 3pm and posts the digest issue", SLATE)
    hub_h = 0.72
    card(s, gx[1], cy, gw[1], hub_h, "Hopscotch API",
         "one OpenAI-compatible key \u2192 4 models from 3 companies", HUB, title_size=16)
    models = [("Claude\nHaiku 5.5", "Anthropic\nModel A: reads pages, finds facts, drafts emails (E2 winner)", GREEN, WHITE),
              ("GPT-6\nLuna", "OpenAI\nModel B: the judge and the email checker", TEAL, WHITE),
              ("Gemini\n3.8 Flash", "Google\ngrades the experiments, so no AI grades itself", PURPLE, WHITE),
              ("Claude\nSonnet 5.5", "Anthropic\ncompared in E2 only", LIGHT, INK)]
    mw = (gw[1] - 3 * 0.12) / 4
    my = cy + hub_h + 0.38
    mh = 2 * h2 + 0.14 - hub_h - 0.38
    for i, (t, sub, fill, ink) in enumerate(models):
        mx = gx[1] + i * (mw + 0.12)
        line(s, gx[1] + gw[1] / 2, cy + hub_h, mx + mw / 2, my)
        card(s, mx, my, mw, mh, t, sub, fill, ink, title_size=13, sub_size=11)
    card(s, gx[2], cy, gw[2], h2, "OpenAI API", "GPT-6 Luna web search finds bio pages for each journey x field search", TINT, INK, border=GRAY)
    card(s, gx[2], cy + h2 + 0.14, gw[2], h2, "Wikipedia \u00b7 Semantic Scholar \u00b7 ORCID",
         "visibility tier, citation counts, job timelines", TINT, INK, title_size=13, border=GRAY)
    card(s, gx[3], cy, gw[3], h2, "Python", "httpx, trafilatura, rapidfuzz: fetch pages, pull text, match quotes; "
                                           f"{n_tests} pytest tests", TINT, INK, border=GRAY)
    card(s, gx[3], cy + h2 + 0.14, gw[3], h2, "Playwright \u00b7 python-pptx",
         "the digest screenshot, and this poster built from the result files", TINT, INK, title_size=13, border=GRAY)

    header(s, x, 12.6, w, "Results")
    text(s, x, 13.36, w, 0.62, [{"runs": [
        ("How we tested: ", {"bold": True}),
        ("12 real public bio pages (7 emerging, 5 well-known) with fact lists AI-drafted and checked by me; planted false "
         "claims and hidden instructions; a third AI company (Google's Gemini) grades. Small samples, so counts, not "
         f"percentages. {n_tests} free unit tests run before every daily run.", {})], "size": 14}])
    if e1 and "D_judge_context" in e1["totals"]["all"]:
        T = e1["totals"]
        cd = CategoryChartData()
        cd.categories = [f"Emerging speakers (of {T['emerging']['A_extractor']['true']})",
                         f"Well-known (of {T['well_known']['A_extractor']['true']})"]
        cd.add_series("Judge v1: quote only", (T["emerging"]["C_judge"]["true"], T["well_known"]["C_judge"]["true"]))
        cd.add_series("Judge v2: quote + page context", (T["emerging"]["D_judge_context"]["true"],
                                                          T["well_known"]["D_judge_context"]["true"]))
        gf = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(x + 0.05), Inches(14.0), Inches(6.9), Inches(3.7), cd)
        ch = gf.chart
        ch.has_title = True
        ch.chart_title.text_frame.text = "E1: true facts kept after the checks"
        ch.chart_title.text_frame.paragraphs[0].runs[0].font.size = Pt(18)
        ch.chart_title.text_frame.paragraphs[0].runs[0].font.bold = True
        ch.has_legend = True
        ch.legend.position = XL_LEGEND_POSITION.BOTTOM
        ch.legend.include_in_layout = False
        ch.legend.font.size = Pt(14)
        plot = ch.plots[0]
        plot.gap_width = 50
        plot.has_data_labels = True
        plot.data_labels.font.size = Pt(18)
        plot.data_labels.font.bold = True
        plot.data_labels.position = XL_LABEL_POSITION.OUTSIDE_END
        for ser, col in zip(plot.series, (RGBColor(0xB6, 0xB1, 0xA9), RED)):
            ser.format.fill.solid()
            ser.format.fill.fore_color.rgb = col
        ch.category_axis.tick_labels.font.size = Pt(14)
        ch.value_axis.visible = False
        ch.value_axis.has_major_gridlines = False
        paras = [{"runs": [
            ("What this shows: ", {"bold": True}),
            ("the first judge saw only the quote and threw out true facts whose organisation was a sentence away, "
             "hurting emerging speakers (short bios) most. Showing it the surrounding text fixed this. ", {}),
            (f"Invented facts kept: {T['all']['D_judge_context']['invented']}.", {"bold": True})], "size": 13, "space": 4}]
        ex = next((x2 for v in (e2 or {}).values() for x2 in v.get("invented_by_extractor") or [] if x2.get("quote_on_page")), None)
        if ex:
            paras.append({"runs": [
                ("Why two checks: ", {"bold": True}),
                (f"in E2, Gemini invented \u201c{ex['claim'].rstrip('.').lower()}\u201d next to a real quote. The code "
                 f"check passed it (the quote is real); only the judge caught it.", {})], "size": 13})
        text(s, x + 0.05, 17.68, 6.9, 1.7, paras)

    text(s, x + 7.1, 13.98, w - 7.2, 0.35, [{"text": "All experiments (cited as E1\u2013E8 across the poster)",
                                              "bold": True, "size": 14, "color": RED}])
    rows = [["Experiment", "Question", "Result"]]
    if e1 and "D_judge_context" in e1["totals"]["all"]:
        T = e1["totals"]
        rows.append(["E1 Fact checks", "Do the checks keep true facts, for emerging and well-known speakers alike?",
                     f"Chart at left: with page context the judge kept {T['emerging']['D_judge_context']['true']}/"
                     f"{T['emerging']['A_extractor']['true']} and {T['well_known']['D_judge_context']['true']}/"
                     f"{T['well_known']['A_extractor']['true']}; 0 invented"])
    if ja:
        rows.append(["Judge test", "Does the judge pass false claims written next to real quotes?",
                     f"{ja['false_missed']} of {ja['false_pairs']} passed as fact; {ja['true_false_alarms']} of "
                     f"{ja['true_pairs']} true claims wrongly rejected"])
    if e2:
        h = e2.get("haiku-5.5", {})
        th = (h.get("totals", {}).get("all", {}).get("D_judge_context") or {})
        others = ", ".join(f"{k.split('-')[0].title()} {((v['totals']['all'].get('D_judge_context') or {}).get('true', 0))} "
                           f"(${v['cost_usd']:.2f})" for k, v in e2.items() if k != "haiku-5.5")
        rows.append(["E2 Model choice", "Which AI model should read the pages?",
                     f"Haiku kept the most true facts: {th.get('true', 0)} (${h.get('cost_usd', 0):.2f}); {others}"])
    if e3:
        rows.append(["E3 Career paths", "Can fixed rules label a career path?",
                     f"Rules {e3['rules_correct']}/{e3['total']}, AI alone {e3['model_correct']}/{e3['total']}; we keep "
                     f"rules (explainable)"])
    if e4:
        rows.append(["E4 Hidden instructions", "Can a web page hijack the AI (fake awards, fake promises)?",
                     f"{e4['planted_reached_digest']} of {e4['pages_x_injections']} reached the digest; "
                     f"{e4['planted_reached_email']} reached an email"])
    if e5:
        rows.append(["E5 Email checker", "Does it catch false claims and promises of money or dates?",
                     f"Caught {e5['caught']}/{e5['planted']}; flagged {e5['false_alarms']}/{e5['clean']} clean drafts "
                     f"(first version 9/10)"])
    if e6:
        rows.append(["E6 Sources", "Do AI-suggested speaker names skew famous?",
                     f"{e6['model']['wikipedia_yes']}/{e6['model']['total']} on Wikipedia vs "
                     f"{e6['directories']['wikipedia_yes']}/{e6['directories']['total']} from our directories"])
    if e7:
        rows.append(["E7 Time saved", "Is vetting a speaker faster with the digest?",
                     f"{e7['minutes_per_person_by_hand']:g} min by hand vs {e7['minutes_per_person_with_digest']:g} min "
                     f"(2 people each, timed by me)"])
    if e8:
        ok = sum(r.get("links_ok", 0) for r in e8["rows"]); n = sum(r.get("links_checked", 0) for r in e8["rows"])
        rows.append(["E8 Directory links", "Do links found on directory pages open the right person?", f"{ok} of {n}"])
    table(s, x + 7.1, 14.35, w - 7.2, rows, [1.85, 3.25, 3.5], size=12, row_h=0.46)

    header(s, x, 19.4, w, "Lessons Learned")
    lessons = [
        ("The judge rejected true facts about emerging speakers", "E1", "Judge sees the quote in its page context"),
        ("First live run found 0 people: AI replies cut off by hidden reasoning", "live run",
         "Larger limits; cut-off replies never reused"),
        ("Checker flagged names, the conference's own dates and its own reasons", "live digests, 3 rounds",
         "Told what is allowed; E5 counts false alarms"),
        ("AI used a wrong model name and guessed web addresses that did not exist", "setup",
         "Every name and source checked live"),
        ("Alphabetical directories: every candidate's surname began with A", "live digest",
         "Shuffle links by date; read other pages"),
        ("A run lost its digest: two copies of the spend ledger conflicted", "GitHub Actions",
         "Workflow merges the two copies"),
        ("Same-day runs read only academic directories: their dates tied", "extra live runs",
         "Rotate by time; one industry directory per run"),
        ("Pages listing \u201cLaw, Debra\u201d were rejected: name not found", "extra live runs",
         "Name check accepts surname first"),
    ]
    PROB, FIX = RGBColor(0xF6, 0xE1, 0xE1), RGBColor(0xDF, 0xEE, 0xE9)
    lw, gapx, gapy, y0 = (w - 0.3 - 3 * 0.12) / 4, 0.12, 0.14, 20.22
    top_h, fix_h = 1.02, 0.7
    for i, (prob, found, fix) in enumerate(lessons):
        lx = x + 0.15 + (i % 4) * (lw + gapx)
        ly = y0 + (i // 4) * (top_h + fix_h + 0.04 + gapy)
        t = text(s, lx, ly, lw, top_h, [
            {"runs": [("Problem: ", {"bold": True, "color": RED}), (prob, {})], "size": 14, "space": 2},
            {"text": f"found by: {found}", "size": 12, "color": GRAY}], fill=PROB, anchor=MSO_ANCHOR.MIDDLE)
        t.name = f"Lesson {i + 1}: problem"
        f = text(s, lx, ly + top_h + 0.04, lw, fix_h, [
            {"runs": [("Fix: ", {"bold": True, "color": GREEN}), (fix, {"bold": True})], "size": 14}],
            fill=FIX, anchor=MSO_ANCHOR.MIDDLE)
        f.name = f"Lesson {i + 1}: fix"

    # ============================ COLUMN 3: ETHICS ============================
    x, w = COL[3]
    header(s, x, 2.51, w, "Ethics")
    text(s, x, 3.28, w, 0.45, [{"text": "Each risk is tied to a design choice, the gap that safeguard still leaves, and the test "
                                        "that checks it.", "size": 15, "color": GRAY}])
    table(s, x + 0.08, 3.75, w - 0.16, [
        ["Risk", "Design response", "Gap in safeguard", "Test"],
        ["Lineup favours famous people", "Directories + nominations; emerging goal; career-path targets",
         "Only sees people online", "E1, E6"],
        ["False facts about real people", "Exact quote, code check, judge from another company, page date",
         "A real quote can be outdated", "E1, judge"],
        ["A page hijacks the AI", "Page text is data, never instructions; quotes must exist", "A judge could be fooled", "E4"],
        ["Promises before OSE approval", "Checker flags money, dates, rooms, travel", "A person can edit after", "E5"],
        ["Over-trusting the tool", "“Quote found”, never “verified”; a person sends", "Approving without reading", "E7"],
        ["Privacy", "Public professional pages only; no LinkedIn or social media; no identity guessing",
         "Page copies cached until deleted", "Code"],
    ], [2.3, 3.75, 2.3, 1.38], size=14, row_h=0.6)

    subheader(s, x, 8.55, w, "Who Is Affected", size=21)
    text(s, x, 9.0, w, 2.7, [
        {"runs": [("Emerging speakers: ", {"bold": True}), ("found by a committee that would miss them; but may get "
                                                         "unwanted invitations, or be asked to speak unpaid.", {})],
         "bullet": True, "space": 3},
        {"runs": [("Committee: ", {"bold": True}), ("less reading and a record that survives turnover; but fewer "
                                                 "scouting skills and relationships.", {})], "bullet": True, "space": 3},
        {"runs": [("Students: ", {"bold": True}), ("a wider range of career paths; but a lineup shaped by who is online.", {})],
         "bullet": True, "space": 3},
        {"runs": [("Bio authors: ", {"bold": True}), ("their writing is used unasked; we link back and never republish it.", {})],
         "bullet": True},
    ], size=18)

    subheader(s, x, 11.25, w, "Tradeoffs", size=21)
    text(s, x, 11.7, w, 3.7, [
        {"runs": [("Strict checks vs fairness: ", {"bold": True}), ("the strict judge dropped far more true facts about "
                                                                  "emerging speakers (E1); we changed the design.", {})],
         "bullet": True, "space": 3},
        {"runs": [("Privacy vs measuring diversity: ", {"bold": True}), ("the tool never guesses gender or race, so it "
                                                                       "cannot count demographic diversity.", {})],
         "bullet": True, "space": 3},
        {"runs": [("Speed vs judgement: ", {"bold": True}), ("review is about 5x faster (E7), which can mean less "
                                                           "reading; every fact keeps its quote visible.", {})],
         "bullet": True, "space": 3},
        {"runs": [("Thin pages vs fairness: ", {"bold": True}), ("a 3-fact minimum keeps stub pages out but hits short "
                                                               "bios most; skipped people are listed.", {})],
         "bullet": True, "space": 3},
        {"runs": [("Fair pay: ", {"bold": True}), ("one honorarium approach for every speaker, so emerging speakers are "
                                                 "not the only ones asked to come unpaid.", {})], "bullet": True},
    ], size=18)

    subheader(s, x, 15.45, w, "Responsibility", size=21)
    text(s, x, 15.9, w, 1.3, [{"text": "The committee member who approves a speaker or sends an email owns that "
                                       "decision. I own the accuracy of what this poster claims, including failure "
                                       "rates. OSE rules apply whatever the tool says.", "size": 18}])

    subheader(s, x, 17.3, w, "If Widely Adopted", size=21)
    text(s, x, 17.75, w, 1.9, [
        {"text": "Models trained on the same web push lineups toward the same names and flood in-demand speakers.",
         "bullet": True, "space": 3},
        {"text": "Students stop scouting through professors and alumni, where many great speakers are found.",
         "bullet": True, "space": 3},
        {"text": "People write bios for AI readers; those with thin online profiles become invisible.", "bullet": True},
    ], size=18)

    subheader(s, x, 19.65, w, "Safeguards", size=21)
    text(s, x, 20.1, w, 1.2, [{"text": "It never sends an email or contacts anyone; at most one follow-up, sent by a "
                                        "person; a do-not-contact list; no promises of money or dates before OSE "
                                        "approval; no LinkedIn or social media; no guessing identity.", "size": 18}])

    header(s, x, 21.45, w, "Limits and Next Steps")
    text(s, x, 22.25, w, 1.7, [
        {"text": "Small samples (12 labelled pages; E7 timed by me on 2 people each way). It only sees people with a "
                 "public web page, and cannot judge speaking skill, availability or fees.", "bullet": True, "space": 3},
        {"text": "Next: interview committee members, repeat E7 with them, add Tavily search and ORCID dates.",
         "bullet": True},
    ], size=17)

    prs.save(OUT)
    return OUT


def render(out):
    """PDF for printing and a JPG preview, via LibreOffice and pdftoppm."""
    import subprocess
    d = out.parent
    subprocess.run(["soffice", "--headless", "--convert-to", "pdf", "--outdir", str(d), str(out)], check=True,
                   capture_output=True)
    pdf = out.with_suffix(".pdf")
    subprocess.run(["pdftoppm", "-jpeg", "-r", "60", "-singlefile", str(pdf), str(d / "poster-preview")], check=True)
    return pdf


if __name__ == "__main__":
    import sys
    out = build()
    print(out)
    if "--render" in sys.argv:
        print(render(out))
