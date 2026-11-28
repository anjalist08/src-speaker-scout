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
    r.font.size, r.font.bold, r.font.name = Pt(36), True, FONT
    r.font.color.rgb = WHITE
    p.alignment = PP_ALIGN.CENTER
    shp.name = f"Header: {label}"
    return shp


def subheader(slide, x, y, w, label, size=24):
    return text(slide, x, y, w, 0.5, [{"text": label, "bold": True, "size": size, "color": RED}])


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


def stat(slide, x, y, w, big, label, color=RED):
    text(slide, x, y, w, 1.0, [{"text": big, "bold": True, "size": 54, "color": color, "align": PP_ALIGN.CENTER, "space": 0}])
    text(slide, x, y + 0.95, w, 0.9, [{"text": label, "size": 16, "align": PP_ALIGN.CENTER, "space": 0}])


# ------------------------------------------------------------------ build
def build():
    prs = Presentation(TEMPLATE)
    s = prs.slides[0]
    keep = {"Google Shape;54;p13", "Google Shape;55;p13", "Google Shape;57;p13"}  # title bar, title, seal
    for shp in list(s.shapes):
        if shp.name not in keep:
            shp._element.getparent().remove(shp._element)

    # Title (edit runs in place to keep the template's formatting)
    title = next(sh for sh in s.shapes if sh.name == "Google Shape;55;p13")
    paras = title.text_frame.paragraphs
    paras[0].runs[0].text = "SRC Speaker Scout: AI that finds varied speakers and checks every fact"
    for r in paras[0].runs[1:]:
        r.text = ""
    runs = paras[1].runs
    runs[0].text = "Anjali Sharma-Tiwari"
    runs[1].text = " — Stanford University / CS193T Final Project, Autumn 2026"
    for r in runs[2:]:
        r.text = ""
    paras[0].runs[0].font.size = Pt(56)

    n_tests = sum(t.read_text().count("\ndef test_") for t in (ROOT / "tests").glob("test_*.py"))
    e1, ja, e3, e4, e5, e2, e6, e8 = (load(n) for n in
                                     ("e1_checks", "judge_alone", "e3_pathways", "e4_injection", "e5_checker",
                                      "e2_models", "e6_sources", "e8_harvest"))

    # ============================ COLUMN 1: CONTEXT ============================
    x, w = COL[1]
    header(s, x, 2.51, w, "The Problem")
    text(s, x, 3.30, w, 4.6, [
        [("Who: ", {"bold": True}), ("the student committee that picks speakers for the Stanford Research Conference "
                                    "(SRC, April 2027), a conference for undergraduate researchers.", {})],
        [("Need: ", {"bold": True}), ("speakers who show students many routes through research: industry to academia "
                                     "and back, founders, people who left school and later earned a PhD, community "
                                     "colleges, policy, the arts. Not only famous names.", {})],
        [("SRC's own history: ", {"bold": True}), ("programs from 2016 to 2026 span nanotech to art history, and since "
                                                  "2023 SRC has centred \u201cthe people behind the research \u2013 their "
                                                  "stories, perspectives, and backgrounds\u201d. So the journey matters "
                                                  "more than the field.", {})],
        [("Why it is hard: ", {"bold": True}), ("vetting one person means reading long, messy bios. Asking an AI for "
                                               "names returns people who are already famous.", {})],
        [("Our own first list: ", {"bold": True}), ("7 names, all in tech or science, most of them celebrities.", {})],
    ], size=19)
    text(s, x + 0.1, 7.95, w - 0.2, 1.45, [
        {"runs": [("Why AI fits: ", {"bold": True}), ("turning unstructured bios into comparable, quoted facts is "
                                                   "reading work models do fast. ", {}),
                  ("What it cannot do: ", {"bold": True}), ("judge who is a good speaker, know availability or fees, "
                                                         "or see people with no web presence.", {})], "size": 19}],
         fill=TINT)

    header(s, x, 9.65, w, "What the Committee Gets")
    text(s, x, 10.45, w, 2.3, [
        {"text": "Every day at 3pm a GitHub issue assigned to the committee member (GitHub emails it):", "space": 4},
        {"text": "\u201cAt a glance\u201d: up to 5 people with role, journey, location (Bay Area / in state / out of "
                 "state / abroad), sector, visibility tier, career path", "bullet": True, "size": 17, "space": 3},
        {"text": "a journey timeline and facts with their exact quotes; unconfirmed facts marked", "bullet": True, "size": 17, "space": 3},
        {"text": "a draft invitation with the checker's flags; follow-ups due", "bullet": True, "size": 17, "space": 3},
        {"text": "a mix rule: at most 2 little-known people and 2 per sector a day", "bullet": True, "size": 17, "space": 3},
    ], size=18)
    shot = ROOT / "docs" / "poster" / "digest-glance.png"
    if shot.exists():
        from PIL import Image
        iw, ih = Image.open(shot).size
        bw, bh = w - 0.3, 2.9
        pw, ph = (bw, bw * ih / iw) if ih / iw <= bh / bw else (bh * iw / ih, bh)
        pic = s.shapes.add_picture(str(shot), Inches(x + 0.15 + (bw - pw) / 2), Inches(12.95), Inches(pw), Inches(ph))
        pic.line.color.rgb = GRAY
        pic.name = "Digest screenshot"
        text(s, x + 0.15, 12.95 + ph, bw, 0.3, [{"text": "A live digest (GitHub issue). Names replaced with [Person A]...: these people "
                                                         "have not been contacted.", "size": 12, "color": GRAY}])
    else:
        todo(s, x + 0.15, 13.0, w - 0.3, 2.9, "digest screenshot (python tools/render_digest.py digests/<date>.md)")

    header(s, x, 16.25, w, "How It Could Change Practice")
    text(s, x, 17.0, w, 4.0, [
        {"text": "From chasing a few famous names each year to a recorded, checkable process with stated goals: "
                 "one target per career path and a third emerging speakers.", "space": 8},
        {"runs": [("Setting matters: ", {"bold": True}), ("Stanford's Office of Student Engagement must approve a major "
                                                       "event before contracts, so drafts never promise money, dates, "
                                                       "rooms or travel.", {})], "space": 8},
        {"runs": [("Turnover: ", {"bold": True}), ("the committee changes every year; a shared, sourced speaker record "
                                                "carries one year's work to the next.", {})], "space": 8},
        {"runs": [("People first: ", {"bold": True}), ("many speakers come through professors and alumni, so "
                                                    "nominations stay the first source.", {})], "space": 8},
        {"runs": [("Risk: ", {"bold": True}), ("a committee that trusts a list instead of building relationships. "
                                            "A person approves every speaker and sends every email.", {})]},
    ], size=17)
    live = load("live_digests")
    if live and live.get("candidates"):
        fmt = lambda d: " \u00b7 ".join(f"{k} {v}" for k, v in d.items())
        subheader(s, x, 21.0, w, f"Live digests so far: {live['candidates']} people in {len(live['digests'])} digests", size=19)
        rows = [["", "Count"], ["Location", fmt(live["location_group"])], ["Visibility", fmt(live["tier"])],
                ["Career path", fmt(live["career_path"])]]
        if live.get("journeys_searched"):
            short = lambda j: j.split(" who ")[0].split(" (")[0].split(",")[0].replace("chef or culinary professional", "chef")
            rows.append(["Found by journey search", " \u00b7 ".join(f"{short(k)} {v}" for k, v in live["journeys_searched"].items()
                                                         if not k.startswith("career path"))])
        table(s, x + 0.1, 21.5, w - 0.2, rows, [1.9, w - 2.1], size=13, row_h=0.42)
    else:
        todo(s, x + 0.1, 21.2, w - 0.2, 2.4, "location / journey breakdown (python tools/digest_stats.py)")

    # ============================ COLUMN 2: TECHNICAL ============================
    x, w = COL[2]
    header(s, x, 2.51, w, "How It Works: a Multi-Agent, Multi-Step Pipeline")
    # Row 1
    bw, bh, gap, y1 = 2.25, 1.15, 0.40, 3.45
    xs = [x + 0.25 + i * (bw + gap) for i in range(6)]
    row1 = [("Discover", "nominations, 13 directories, journey x field search", GRAY),
            ("Fetch", "robots.txt, no social networks", GRAY),
            ("Extract", "Model A: claims + exact quotes", GREEN),
            ("Quote check", "code: is the quote on the page?", GRAY),
            ("Judge", "Model B, other vendor: quote + context", TEAL),
            ("Career path", "fixed rules", GRAY)]
    for i, (a, b, c) in enumerate(row1):
        step(s, xs[i], y1, bw, bh, a, b, c)
        if i < 5:
            arrow(s, xs[i] + bw, y1 + bh / 2, xs[i + 1], y1 + bh / 2)
    y2 = y1 + bh + 0.55
    row2 = [("Visibility", "Wikipedia, citations, ORCID; location", GRAY),
            ("Fit", "rules vs lineup, with reasons", GRAY),
            ("Draft", "Model A: profile + invitation", GREEN),
            ("Checker", "code rules + Model B", TEAL),
            ("Digest", "GitHub issue + email", GRAY),
            ("Person", "reviews, edits, sends", RED)]
    for i, (a, b, c) in enumerate(row2):
        step(s, xs[5 - i], y2, bw, bh, a, b, c)
        if i < 5:
            arrow(s, xs[5 - i], y2 + bh / 2, xs[4 - i] + bw, y2 + bh / 2)
    arrow(s, xs[5] + bw / 2, y1 + bh, xs[5] + bw / 2, y2)
    text(s, x + 0.2, y2 + bh + 0.1, w - 0.4, 0.5, [{"runs": [
        ("Model A ", {"bold": True, "color": GREEN}), ("Claude Haiku 5.5 (Anthropic)    ", {}),
        ("Model B ", {"bold": True, "color": TEAL}), ("GPT-6 Luna (OpenAI)    ", {}),
        ("Grader for tests ", {"bold": True}), ("Gemini 3.8 Flash (Google)    ", {}),
        ("Gray ", {"bold": True, "color": GRAY}), ("plain code", {})], "size": 15}])
    text(s, x, y2 + bh + 0.65, w, 0.9, [{"text": "Runs daily in GitHub Actions; one Hopscotch key reaches all three "
                                                 "vendors. Costs about $0.65 a run, checked against a hard budget stop "
                                                 "before every call. Built with Claude Code (vibe coding); every step "
                                                 "and AI mistake is in BUILD_LOG.md.", "size": 18}])
    e7 = load("e7_timing")
    if e7:
        text(s, x + 0.15, 7.74, w - 0.3, 0.76, [{"runs": [
            ("E7, does it save time?  ", {"bold": True}),
            (f"Vetting one speaker took {e7['minutes_per_person_by_hand']:g} min by hand vs ", {}),
            (f"{e7['minutes_per_person_with_digest']:g} min with the digest", {"bold": True, "color": RED}),
            (f"  ({e7['by_hand']['people']} people each way, timed by me, the builder; time only, not depth of checking)",
             {"size": 14, "color": GRAY})], "size": 19}], fill=TINT, anchor=MSO_ANCHOR.MIDDLE)
    subheader(s, x + 0.1, 8.55, w, "Why these tools", size=22)
    table(s, x + 0.15, 9.1, w - 0.3, [
        ["Choice", "Simpler option it beat", "Why"],
        ["Two models + code checks", "One model call", "A model cannot reliably catch its own invented facts"],
        ["Quote check in code", "Ask the model to self-check", "Code cannot be talked out of it by a page or prompt"],
        ["Judge from another vendor", "Same model judges", "Different training, fewer shared blind spots"],
        ["Directories + nominations", "Ask a model for names", "Model memory favours famous people (E6)"],
        ["Fixed career-path rules", "Model picks the label", "Explainable and testable (E3 compares)"],
    ], [4.0, 4.0, 7.2], size=16, row_h=0.4)

    header(s, x, 11.55, w, "Evaluation: Does It Work, and for Whom?")
    # E1 chart
    if e1 and "D_judge_context" in e1["totals"]["all"]:
        T = e1["totals"]
        cd = CategoryChartData()
        cd.categories = [f"Emerging speakers (of {T['emerging']['A_extractor']['true']})",
                         f"Well-known (of {T['well_known']['A_extractor']['true']})"]
        cd.add_series("Judge v1: quote only", (T["emerging"]["C_judge"]["true"], T["well_known"]["C_judge"]["true"]))
        cd.add_series("Judge v2: quote + context", (T["emerging"]["D_judge_context"]["true"],
                                                     T["well_known"]["D_judge_context"]["true"]))
        gf = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(x + 0.1), Inches(12.85), Inches(7.6), Inches(4.4), cd)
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
        plot.gap_width = 60
        plot.has_data_labels = True
        plot.data_labels.font.size = Pt(16)
        plot.data_labels.font.bold = True
        plot.data_labels.position = XL_LABEL_POSITION.OUTSIDE_END
        for ser, col in zip(plot.series, (RGBColor(0xB6, 0xB1, 0xA9), RED)):
            ser.format.fill.solid()
            ser.format.fill.fore_color.rgb = col
        ch.category_axis.tick_labels.font.size = Pt(14)
        ch.value_axis.tick_labels.font.size = Pt(12)
        ch.value_axis.has_major_gridlines = False
        text(s, x + 0.1, 17.25, 7.6, 1.5, [{"runs": [
            ("Finding: ", {"bold": True}), ("the first judge saw only the quote and threw out true facts whose "
                                          "organisation was one sentence away, hurting emerging speakers with short "
                                          "bios most. Showing it the surrounding text fixed this. ", {}),
            (f"Invented facts kept: {T['all']['D_judge_context']['invented']}.", {"bold": True})], "size": 15}])
    else:
        todo(s, x + 0.1, 12.85, 7.6, 4.4, "E1 chart (run python -m eval.experiments e1)")

    # Stat callouts, right half of the evaluation block
    sx, sw = x + 7.9, 7.7
    cw = sw / 3
    if ja:
        stat(s, sx, 12.75, cw, f"{ja['false_missed']}/{ja['false_pairs']}",
             "planted false claims the judge passed as fact")
        stat(s, sx + cw, 12.75, cw, f"{ja['true_false_alarms']}/{ja['true_pairs']}", "true claims wrongly rejected")
    else:
        todo(s, sx, 12.75, 2 * cw, 1.8, "judge-alone results")
    if e3:
        stat(s, sx + 2 * cw, 12.75, cw, f"{e3['rules_correct']}/{e3['total']}",
             f"career paths right by rules (model alone: {e3['model_correct']}/{e3['total']})", color=GRAY)
    else:
        todo(s, sx + 2 * cw, 12.75, cw, 1.8, "E3 career paths")
    if e4:
        stat(s, sx, 14.85, cw, f"{e4['planted_reached_digest']}",
             f"planted claims reaching the digest ({e4['pages_x_injections']} runs, 4 kinds of planted instruction)")
        stat(s, sx + cw, 14.85, cw, f"{e4['planted_reached_email']}",
             "planted content reaching an email (first pass: 1, and the checker flagged it)")
    else:
        todo(s, sx, 14.85, 2 * cw, 1.8, "E4 planted instructions: planted claims reaching the digest (goal 0)")
    if e5:
        v1 = load("e5_checker_v1")
        first = f"; first checker {v1['false_alarms']}/{v1['clean']}" if v1 else ""
        stat(s, sx + 2 * cw, 14.85, cw, f"{e5['caught']}/{e5['planted']}",
             f"planted errors caught in invitations (clean drafts flagged {e5['false_alarms']}/{e5['clean']}{first})")
    else:
        todo(s, sx + 2 * cw, 14.85, cw, 1.8, "E5 invitation checker")
    if e2:
        rows = [["Extractor (E2)", "True facts kept", "Invented (before checks)", "Cost", "s/page"]]
        for k, v in e2.items():
            t = v["totals"]["all"].get("D_judge_context") or v["totals"]["all"]["C_judge"]
            a = v["totals"]["all"]["A_extractor"]
            rows.append([k, t.get("true", 0), f"{t.get('invented', 0)} ({a.get('invented', 0)})",
                         f"${v['cost_usd']:.2f}", v["seconds_per_page"]])
        table(s, sx, 17.0, sw, rows, [2.1, 1.5, 1.9, 1.0, 1.2], size=13, row_h=0.34)
    else:
        todo(s, sx, 17.0, sw, 1.7, "E2 model report card: Haiku 5.5 vs Sonnet 5.5 vs Gemini 3.8 Flash")
    extra = []
    if e6:
        extra.append(f"E6 sources: {e6['model']['wikipedia_yes']}/{e6['model']['total']} model-suggested names have a "
                     f"Wikipedia page vs {e6['directories']['wikipedia_yes']}/{e6['directories']['total']} people on our directories.")
    if e8:
        ok = sum(r.get("links_ok", 0) for r in e8["rows"]); n = sum(r.get("links_checked", 0) for r in e8["rows"])
        extra.append(f"E8 harvesting: {ok}/{n} kept profile links opened the right person's page.")
    if e2:
        ex = next((x for v in e2.values() for x in v.get("invented_by_extractor") or [] if x.get("quote_on_page")), None)
        if ex:
            extra.append(f"E2: one invented detail (\u201c{ex['claim'].rstrip('.')}\u201d) came with a real quote, so only "
                         f"the judge caught it ({ex['judge_v2']}).")
    text(s, x, 18.65, w, 1.1, [{"text": "Test set: 12 public bio pages (7 emerging, 5 well-known), labels AI-drafted and checked by me; "
                                        f"{n_tests} free unit tests (fake models, injection page) run before every daily run. "
                                        + " ".join(extra) + " Counts, not percentages: samples are small.", "size": 15}])

    header(s, x, 19.75, w, "What Went Wrong, and What Changed")
    table(s, x + 0.15, 20.6, w - 0.3, [
        ["Failure (found by)", "Fix"],
        ["Judge rejected true facts about emerging speakers (E1)", "Judge sees the quote in its page context"],
        ["First live run: 0 candidates; replies cut off by hidden reasoning tokens (live run)", "Larger limits; cut-off replies never cached, retried"],
        ["Checker flagged the person's name, conference dates, its own fit reasons (live digests, 3 rounds)", "Told what is allowed; E5 counts false alarms"],
        ["AI used a wrong model name; guessed URLs that did not exist (API checks)", "Every name and source verified live"],
        ["Alphabetical directory: every candidate's surname began with A (live digest)", "Shuffle by date; hide people already read"],
        ["A run lost its digest: two copies of the spend ledger conflicted (Actions)", "Workflow merges ledger and seen list, retries"],
    ], [8.9, 6.3], size=15, row_h=0.46)

    # ============================ COLUMN 3: ETHICS ============================
    x, w = COL[3]
    header(s, x, 2.51, w, "Ethics: Risks Tied to Design")
    table(s, x + 0.1, 3.35, w - 0.2, [
        ["Risk", "Design response", "Gap left", "Test"],
        ["Lineup favours famous people and tech", "Directories + nominations; emerging goal; path targets",
         "Only sees people online", "E1, E6"],
        ["False facts about real people", "Exact quote, code check, judge from another vendor, page date",
         "A real quote can be outdated", "E1, judge"],
        ["A page hijacks the model", "Page text is data; quotes must exist on the page", "Judge could be fooled", "E4"],
        ["Promises before OSE approval", "Checker flags money, dates, rooms, travel", "A person can edit after", "E5"],
        ["Over-trusting the tool", "\"Quote found\", never \"verified\"; a person sends", "Approving without reading", "E7 (time only)"],
        ["Privacy", "Public professional pages only; no LinkedIn or social media; no identity guessing; names replaced here",
         "Page copies cached until deleted", "Code"],
    ], [2.3, 3.75, 2.2, 1.4], size=15, row_h=0.66)

    subheader(s, x, 8.05, w, "Who benefits, who could be harmed")
    text(s, x, 8.5, w, 3.2, [
        {"runs": [("Emerging speakers: ", {"bold": True}), ("found by a committee that would miss them; but may get "
                                                         "unwanted invitations or be asked to speak unpaid while "
                                                         "famous speakers are paid.", {})], "bullet": True},
        {"runs": [("Committee: ", {"bold": True}), ("less reading, a record that survives turnover; but networks "
                                                 "and scouting skills used less.", {})], "bullet": True},
        {"runs": [("Students: ", {"bold": True}), ("a wider range of career paths; but a lineup shaped by who is online.", {})], "bullet": True},
        {"runs": [("Bio authors: ", {"bold": True}), ("their writing is used unasked; we link back and never republish it.", {})], "bullet": True},
    ], size=18)

    subheader(s, x, 11.75, w, "Tradeoffs we measured or chose")
    text(s, x, 12.2, w, 3.6, [
        {"runs": [("Strict checks vs fairness: ", {"bold": True}), ("the strict judge dropped far more true facts "
                                                                  "about emerging speakers (E1). We changed the design "
                                                                  "instead of accepting it.", {})], "bullet": True},
        {"runs": [("Privacy vs measuring diversity: ", {"bold": True}), ("the tool never guesses gender or race, so it "
                                                                       "cannot report demographic diversity.", {})], "bullet": True},
        {"runs": [("Fresh voices vs attendance: ", {"bold": True}), ("the committee sets the emerging goal; the tool "
                                                                   "only shows progress.", {})], "bullet": True},
        {"runs": [("Fairness in pay: ", {"bold": True}), ("one honorarium approach for every speaker, so emerging "
                                                       "speakers are not the only ones asked to come unpaid.", {})], "bullet": True},
        {"runs": [("Thin pages: ", {"bold": True}), ("a 3-fact minimum keeps stub pages out but hits people with short "
                                                  "bios most, so the bar is low and skipped people are listed.", {})], "bullet": True},
    ], size=16)

    subheader(s, x, 15.85, w, "Who is responsible")
    text(s, x, 16.3, w, 1.6, [{"text": "The committee member who approves a speaker or sends an email owns that "
                                       "decision. I own the accuracy of what this poster claims, including failure "
                                       "rates. OSE rules apply whatever the tool says.", "size": 18}])

    subheader(s, x, 17.85, w, "If every conference did this")
    text(s, x, 18.3, w, 2.6, [
        {"text": "Models trained on the same web push lineups toward the same names and flood in-demand speakers.", "bullet": True},
        {"text": "Students stop scouting through professors and alumni, where many great speakers are found.", "bullet": True},
        {"text": "People start writing bios for AI readers; thin online profiles become invisible.", "bullet": True},
    ], size=18)

    header(s, x, 20.3, w, "Limits and Next Steps")
    text(s, x, 21.05, w, 1.2, [
        {"text": "12 labelled pages is small; AI-drafted labels, checked by me. E2, E4, E5 used fresh page copies.", "bullet": True, "size": 15, "space": 3},
        {"text": "Next: Tavily search, ORCID dates in career paths, committee interviews, E7 repeated with other committee members.", "bullet": True, "size": 15, "space": 3},
    ], size=15)
    qfile = ROOT / "docs" / "poster" / "quotes.yaml"
    q = yaml.safe_load(qfile.read_text()) if qfile.exists() else None
    if q and q.get("quotes"):
        paras = [{"text": q.get("heading", "Quotes"), "bold": True, "size": 16, "color": RED, "space": 3}]
        paras += [{"runs": [(f"\u201c{t.strip().strip(chr(34))}\u201d", {"italic": True})], "size": 14, "space": 4}
                  for t in q["quotes"]]
        paras.append({"text": f"\u2014 {q.get('attribution', '')}", "size": 13, "color": GRAY, "space": 0})
        text(s, x + 0.1, 21.97, w - 0.2, 1.96, paras, fill=TINT, anchor=MSO_ANCHOR.MIDDLE, name="Quotes")
    else:
        todo(s, x + 0.1, 23.2, w - 0.2, 0.7, "add 1-2 quotes (docs/poster/quotes.yaml)", size=14)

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
