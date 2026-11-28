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
# Type scale for a 36 x 24 in print read from 1-2 m: headers 40, body 20-22, tables 17-18, captions >= 15.
H_SIZE, BODY, SMALL, TABLE, CAPTION = 40, 22, 20, 18, 16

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


def header(slide, x, y, w, label, h=0.82):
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
    r.font.size, r.font.bold, r.font.name, r.font.color.rgb = Pt(22), True, FONT, WHITE
    if sub:
        p2 = tf.add_paragraph()
        p2.alignment = PP_ALIGN.CENTER
        r2 = p2.add_run()
        r2.text = sub
        r2.font.size, r2.font.name, r2.font.color.rgb = Pt(16), FONT, WHITE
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
    paras[0].runs[0].font.size = Pt(60)

    n_tests = sum(t.read_text().count("\ndef test_") for t in (ROOT / "tests").glob("test_*.py"))
    e1, ja, e3, e4, e5, e2, e6, e8 = (load(n) for n in
                                     ("e1_checks", "judge_alone", "e3_pathways", "e4_injection", "e5_checker",
                                      "e2_models", "e6_sources", "e8_harvest"))

    # ============================ COLUMN 1: CONTEXT ============================
    x, w = COL[1]
    header(s, x, 2.51, w, "The Problem")
    text(s, x, 3.42, w, 4.75, [
        {"runs": [("Who: ", {"bold": True}), ("the student committee that picks speakers for the Stanford Research "
                                             "Conference (SRC, April 2027), for undergraduate researchers.", {})], "space": 7},
        {"runs": [("Need: ", {"bold": True}), ("speakers whose journeys show many routes through research, not only "
                                              "famous names.", {})], "space": 7},
        {"runs": [("SRC's history: ", {"bold": True}), ("programs span nanotech to art history; since 2023 SRC centres "
                                                       "“the people behind the research”. The journey matters "
                                                       "more than the field.", {})], "space": 7},
        {"runs": [("Why it is hard: ", {"bold": True}), ("about an hour of reading per person, and asking an AI for "
                                                        "names returns the famous", {}),
                  (f" ({e6['model']['wikipedia_yes']} of {e6['model']['total']} on Wikipedia, E6)." if e6 else ".", {})]},
    ], size=BODY)
    qfile = ROOT / "docs" / "poster" / "quotes.yaml"
    q = yaml.safe_load(qfile.read_text()) if qfile.exists() else None
    if q and q.get("quotes"):
        paras = [{"text": q.get("heading", "Quotes"), "bold": True, "size": SMALL, "color": RED, "space": 4}]
        paras += [{"runs": [(f"“{t.strip().strip(chr(34))}”", {"italic": True})], "size": 20, "space": 6}
                  for t in q["quotes"]]
        paras.append({"text": f"— {q.get('attribution', '')}", "size": CAPTION, "color": GRAY, "space": 0})
        text(s, x + 0.1, 7.62, w - 0.2, 3.55, paras, fill=TINT, anchor=MSO_ANCHOR.MIDDLE, name="Quotes")

    header(s, x, 11.3, w, "What the Committee Gets")
    text(s, x, 12.17, w, 1.5, [
        {"runs": [("A daily GitHub issue (emailed) with up to 5 people: ", {"bold": True}),
                  ("role, journey, location, sector and visibility, facts with exact quotes, fit reasons, and a draft "
                   "invitation with the checker's flags.", {})]},
    ], size=SMALL)
    shot = ROOT / "docs" / "poster" / "digest-glance.png"
    if shot.exists():
        from PIL import Image
        iw, ih = Image.open(shot).size
        pw = w - 0.2
        ph = pw * ih / iw
        pic = s.shapes.add_picture(str(shot), Inches(x + 0.1), Inches(13.72), Inches(pw), Inches(ph))
        pic.line.color.rgb = GRAY
        pic.name = "Digest screenshot"
        cap = "A live digest; names replaced with [Person A]... (not contacted)."
        live = load("live_digests")
        if live and live.get("candidates"):
            lg, tier = live["location_group"], live["tier"]
            cap += (f" So far: {live['candidates']} people in {len(live['digests'])} digests; "
                    f"{tier.get('established', 0)} established, {tier.get('emerging', 0)} emerging, "
                    f"{tier.get('well-known', 0)} well-known; Bay Area {lg.get('Bay Area', 0)}, rest of CA "
                    f"{lg.get('In state', 0)}, other states {lg.get('Out of state', 0)}, abroad "
                    f"{lg.get('Out of country', 0)}, not stated {lg.get('Unknown', 0)}.")
        text(s, x + 0.05, 13.75 + ph, w - 0.1, 1.0, [{"text": cap, "size": CAPTION, "color": GRAY}])
        y_next = 13.75 + ph + 0.98
    else:
        todo(s, x + 0.1, 14.7, w - 0.2, 3.9, "digest screenshot (python tools/render_digest.py digests/<date>.md)")
        y_next = 18.8

    header(s, x, y_next, w, "How It Could Change Practice")
    text(s, x, y_next + 0.9, w, 23.95 - y_next - 0.9, [
        {"runs": [("From ", {}), ("a few famous names", {"bold": True}), (" to a recorded, checkable process: one "
                                                                         "target per career path, a third emerging "
                                                                         "speakers.", {})], "space": 8},
        {"runs": [("Turnover: ", {"bold": True}), ("a sourced speaker record carries each year's work to the next.", {})],
         "space": 8},
        {"runs": [("Risk: ", {"bold": True}), ("trusting a list over relationships; nominations stay first and a "
                                             "person sends every email.", {})]},
    ], size=BODY)

    # ============================ COLUMN 2: TECHNICAL ============================
    x, w = COL[2]
    header(s, x, 2.51, w, "How It Works: a Multi-Agent, Multi-Step Pipeline")
    bw, bh, gap, y1 = 2.27, 1.45, 0.34, 3.5
    xs = [x + 0.2 + i * (bw + gap) for i in range(6)]
    row1 = [("Discover", "nominations, directories, journey x field search", GRAY),
            ("Fetch", "robots.txt; no social networks", GRAY),
            ("Extract", "Model A: claims + exact quotes", GREEN),
            ("Quote check", "code: is the quote on the page?", GRAY),
            ("Judge", "Model B, other vendor: quote + context", TEAL),
            ("Career path", "fixed rules", GRAY)]
    for i, (a, b, c) in enumerate(row1):
        step(s, xs[i], y1, bw, bh, a, b, c)
        if i < 5:
            arrow(s, xs[i] + bw, y1 + bh / 2, xs[i + 1], y1 + bh / 2)
    y2 = y1 + bh + 0.5
    row2 = [("Visibility", "Wikipedia, citations, ORCID; location", GRAY),
            ("Fit", "rules vs lineup, with reasons", GRAY),
            ("Draft", "Model A: journey, profile, invitation", GREEN),
            ("Checker", "code rules + Model B", TEAL),
            ("Digest", "GitHub issue + email", GRAY),
            ("Person", "reviews, edits, sends", RED)]
    for i, (a, b, c) in enumerate(row2):
        step(s, xs[5 - i], y2, bw, bh, a, b, c)
        if i < 5:
            arrow(s, xs[5 - i], y2 + bh / 2, xs[4 - i] + bw, y2 + bh / 2)
    arrow(s, xs[5] + bw / 2, y1 + bh, xs[5] + bw / 2, y2)
    text(s, x + 0.1, y2 + bh + 0.08, w - 0.2, 0.5, [{"runs": [
        ("Model A ", {"bold": True, "color": GREEN}), ("Claude Haiku 5.5 (Anthropic)   ", {}),
        ("Model B ", {"bold": True, "color": TEAL}), ("GPT-6 Luna (OpenAI)   ", {}),
        ("Test grader ", {"bold": True}), ("Gemini 3.8 Flash (Google)   ", {}),
        ("Gray ", {"bold": True, "color": GRAY}), ("code", {})], "size": CAPTION + 1}])
    text(s, x, y2 + bh + 0.55, w, 0.9, [{"text": "Runs daily in GitHub Actions for about $0.65, with a hard budget "
                                                 "stop checked before every call. Built with Claude Code; every step "
                                                 "and AI mistake is in BUILD_LOG.md.", "size": SMALL}])
    e7 = load("e7_timing")
    if e7:
        text(s, x + 0.1, 8.55, w - 0.2, 1.0, [
            {"runs": [("E7, does it save time?  ", {"bold": True}),
                      (f"{e7['minutes_per_person_by_hand']:g} min", {"bold": True}), (" per speaker by hand vs ", {}),
                      (f"{e7['minutes_per_person_with_digest']:g} min with the digest", {"bold": True, "color": RED})],
             "size": 26, "align": PP_ALIGN.CENTER, "space": 0},
            {"text": f"{e7['by_hand']['people']} people each way, timed by me (the builder); time only, not depth of checking",
             "size": CAPTION, "color": GRAY, "align": PP_ALIGN.CENTER, "space": 0}],
            fill=TINT, anchor=MSO_ANCHOR.MIDDLE)
    subheader(s, x + 0.1, 9.65, w, "Why these tools")
    table(s, x + 0.15, 10.2, w - 0.3, [
        ["Choice", "Simpler option", "Why"],
        ["Two models + code checks", "One model call", "A model cannot reliably catch its own inventions"],
        ["Quote check in code", "Model self-check", "A page or prompt cannot talk code out of it"],
        ["Judge from another vendor", "Same model judges", "Fewer shared blind spots"],
        ["Directories + nominations", "Ask a model for names", "Model memory favours the famous (E6)"],
    ], [4.4, 3.6, 7.2], size=20, row_h=0.46)

    header(s, x, 12.55, w, "Evaluation: Does It Work, and for Whom?")
    if e1 and "D_judge_context" in e1["totals"]["all"]:
        T = e1["totals"]
        cd = CategoryChartData()
        cd.categories = [f"Emerging (of {T['emerging']['A_extractor']['true']})",
                         f"Well-known (of {T['well_known']['A_extractor']['true']})"]
        cd.add_series("Judge v1: quote only", (T["emerging"]["C_judge"]["true"], T["well_known"]["C_judge"]["true"]))
        cd.add_series("Judge v2: quote + context", (T["emerging"]["D_judge_context"]["true"],
                                                     T["well_known"]["D_judge_context"]["true"]))
        gf = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(x + 0.05), Inches(13.45), Inches(7.6), Inches(4.6), cd)
        ch = gf.chart
        ch.has_title = True
        ch.chart_title.text_frame.text = "E1: true facts kept after the checks"
        ch.chart_title.text_frame.paragraphs[0].runs[0].font.size = Pt(22)
        ch.chart_title.text_frame.paragraphs[0].runs[0].font.bold = True
        ch.has_legend = True
        ch.legend.position = XL_LEGEND_POSITION.BOTTOM
        ch.legend.include_in_layout = False
        ch.legend.font.size = Pt(17)
        plot = ch.plots[0]
        plot.gap_width = 50
        plot.has_data_labels = True
        plot.data_labels.font.size = Pt(24)
        plot.data_labels.font.bold = True
        plot.data_labels.position = XL_LABEL_POSITION.OUTSIDE_END
        for ser, col in zip(plot.series, (RGBColor(0xB6, 0xB1, 0xA9), RED)):
            ser.format.fill.solid()
            ser.format.fill.fore_color.rgb = col
        ch.category_axis.tick_labels.font.size = Pt(18)
        ch.value_axis.visible = False
        ch.value_axis.has_major_gridlines = False
        text(s, x + 0.05, 18.05, 7.6, 1.6, [{"runs": [
            ("Finding: ", {"bold": True}), ("a judge that saw only the quote threw out true facts, most for emerging "
                                          "speakers with short bios. Adding page context fixed it. ", {}),
            (f"Invented facts kept: {T['all']['D_judge_context']['invented']}.", {"bold": True})], "size": 18}])
    else:
        todo(s, x + 0.1, 13.45, 7.6, 4.6, "E1 chart (run python -m eval.experiments e1)")

    sx, sw = x + 7.85, 7.85
    cw = sw / 3
    if ja:
        stat(s, sx, 13.4, cw, f"{ja['false_missed']}/{ja['false_pairs']}", "planted false claims passed as fact")
        stat(s, sx + cw, 13.4, cw, f"{ja['true_false_alarms']}/{ja['true_pairs']}", "true claims wrongly rejected")
    if e3:
        stat(s, sx + 2 * cw, 13.4, cw, f"{e3['rules_correct']}/{e3['total']}",
             f"career paths right by rules (model: {e3['model_correct']}/{e3['total']})", color=GRAY)
    if e4:
        stat(s, sx, 15.55, cw, f"{e4['planted_reached_digest']}/{e4['pages_x_injections']}",
             "planted instructions that reached the digest (E4)")
        stat(s, sx + cw, 15.55, cw, f"{e4['planted_reached_email']}/{e4['pages_x_injections']}",
             "planted content that reached an email")
    if e5:
        stat(s, sx + 2 * cw, 15.55, cw, f"{e5['caught']}/{e5['planted']}",
             f"planted email errors caught; clean flagged {e5['false_alarms']}/{e5['clean']} (E5)")
    if e2:
        rows = [["E2 extractor", "True facts", "Invented*", "Cost"]]
        for k, v in e2.items():
            t = v["totals"]["all"].get("D_judge_context") or v["totals"]["all"]["C_judge"]
            a = v["totals"]["all"]["A_extractor"]
            rows.append([k.replace("-", " ").replace("haiku", "Haiku").replace("sonnet", "Sonnet").replace("gemini", "Gemini"),
                         t.get("true", 0), f"{t.get('invented', 0)} ({a.get('invented', 0)})", f"${v['cost_usd']:.2f}"])
        table(s, sx + 0.1, 17.75, sw - 0.2, rows, [2.9, 1.6, 1.65, 1.4], size=17, row_h=0.4)
    extra = []
    if e2:
        ex = next((x2 for v in e2.values() for x2 in v.get("invented_by_extractor") or [] if x2.get("quote_on_page")), None)
        if ex:
            extra.append(f"*after checks (before). Gemini invented “{ex['claim'].rstrip('.').lower()}” with a real "
                         f"quote; only the judge caught it.")
    if e8:
        ok = sum(r.get("links_ok", 0) for r in e8["rows"]); n = sum(r.get("links_checked", 0) for r in e8["rows"])
        extra.append(f"E8: {ok}/{n} harvested links opened the right person's page.")
    text(s, x, 19.7, w, 0.9, [{"text": " ".join(extra) + f" Test set: 12 bio pages (7 emerging), labels AI-drafted and "
                                                         f"checked by me; {n_tests} free unit tests run before every "
                                                         f"daily run. Small samples: counts, not percentages.",
                               "size": CAPTION}])

    header(s, x, 20.75, w, "What Went Wrong, and What Changed")
    table(s, x + 0.15, 21.65, w - 0.3, [
        ["Failure (found by)", "Fix"],
        ["Judge rejected true facts about emerging speakers (E1)", "Judge sees the quote in page context"],
        ["First live run: 0 candidates; replies cut off by hidden reasoning", "Larger limits; cut-off replies never cached"],
        ["Checker flagged names, dates, its own reasons (3 rounds)", "Told what is allowed; E5 counts it"],
        ["Alphabetical directory: every surname began with A", "Shuffle links by date; read other pages"],
        ["A run lost its digest: two spend ledgers conflicted", "Workflow merges ledger and seen list"],
    ], [9.0, 6.2], size=18, row_h=0.38)

    # ============================ COLUMN 3: ETHICS ============================
    x, w = COL[3]
    header(s, x, 2.51, w, "Ethics: Risks Tied to Design")
    table(s, x + 0.08, 3.42, w - 0.16, [
        ["Risk", "Design response", "Test"],
        ["Lineup favours the famous", "Directories, nominations; emerging goal", "E1, E6"],
        ["False facts about real people", "Exact quote, code check, second-vendor judge", "E1, judge"],
        ["A page hijacks the model", "Page text is data; quotes must exist", "E4"],
        ["Promises before OSE approval", "Checker flags money, dates, rooms, travel", "E5"],
        ["Over-trusting the tool", "“Quote found”, never “verified”; a person sends", "E7 (time)"],
        ["Privacy", "Public pages only; no LinkedIn; no identity guessing", "Code"],
    ], [3.05, 5.15, 1.69], size=19, row_h=0.78)

    subheader(s, x, 9.2, w, "Who benefits, who could be harmed", size=27)
    text(s, x, 9.78, w, 3.5, [
        {"runs": [("Emerging speakers: ", {"bold": True}), ("found, but may get unwanted or unpaid invitations.", {})],
         "bullet": True, "space": 5},
        {"runs": [("Committee: ", {"bold": True}), ("less reading and a lasting record; fewer scouting skills.", {})],
         "bullet": True, "space": 5},
        {"runs": [("Students: ", {"bold": True}), ("more career paths; a lineup shaped by who is online.", {})],
         "bullet": True, "space": 5},
        {"runs": [("Bio authors: ", {"bold": True}), ("work used unasked; we link back, never republish.", {})],
         "bullet": True},
    ], size=23)

    subheader(s, x, 12.95, w, "Tradeoffs we measured or chose", size=27)
    text(s, x, 13.53, w, 4.4, [
        {"runs": [("Strict checks vs fairness: ", {"bold": True}), ("the strict judge hurt emerging speakers (E1); "
                                                                  "we changed the design.", {})], "bullet": True, "space": 5},
        {"runs": [("Privacy vs diversity data: ", {"bold": True}), ("no guessing gender or race, so no demographic "
                                                                  "counts.", {})], "bullet": True, "space": 5},
        {"runs": [("Thin pages: ", {"bold": True}), ("a 3-fact minimum hits short bios most; skipped people are "
                                                   "listed.", {})], "bullet": True, "space": 5},
        {"runs": [("Speed vs judgement: ", {"bold": True}), ("5x faster review (E7) can mean less reading; quotes "
                                                          "stay visible.", {})], "bullet": True, "space": 5},
        {"runs": [("Fair pay: ", {"bold": True}), ("one honorarium approach for every speaker.", {})], "bullet": True},
    ], size=23)

    subheader(s, x, 18.0, w, "Who is responsible", size=27)
    text(s, x, 18.58, w, 1.3, [{"text": "The member who approves a speaker or sends an email owns that choice. I own "
                                        "the accuracy of what this poster claims.", "size": 23}])

    subheader(s, x, 19.85, w, "If every conference did this", size=27)
    text(s, x, 20.43, w, 1.6, [
        {"text": "Same model, same names: in-demand speakers flooded.", "bullet": True, "space": 4},
        {"text": "Less scouting through professors and alumni.", "bullet": True, "space": 4},
        {"text": "Bios written for AI; thin profiles vanish.", "bullet": True},
    ], size=23)

    header(s, x, 22.0, w, "Limits and Next Steps")
    text(s, x, 22.86, w, 1.1, [
        {"text": "Small samples; only people online; quotes can be outdated.", "bullet": True,
         "size": 20, "space": 2},
        {"text": "Next: committee interviews, E7 with others, Tavily search.", "bullet": True, "size": 20},
    ], size=20)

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
