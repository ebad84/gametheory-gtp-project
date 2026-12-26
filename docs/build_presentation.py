#!/usr/bin/env python3
"""Build the complete Persian presentation (26 slides) for the GTP project.

Output: docs/GTP_Presentation.pptx
Run:    python docs/build_presentation.py

The deck uses a 16:9 emerald theme, RTL Persian text (Tahoma), LTR code/formula
blocks (Consolas), data read from the real project outputs, and presenter notes.
"""
from __future__ import annotations

import argparse
import csv
import io
import json
from pathlib import Path

from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"
DEST = Path(__file__).resolve().parent / "GTP_Presentation.pptx"

SW, SH = 13.333, 7.5
M = 0.55
CW = SW - 2 * M

FA = "Tahoma"
MONO = "Consolas"


def rgb(h: str) -> RGBColor:
    return RGBColor.from_string(h)


C900 = rgb("022C22")
C800 = rgb("064E3B")
C700 = rgb("047857")
C600 = rgb("059669")
C500 = rgb("10B981")
C300 = rgb("6EE7B7")
C100 = rgb("D1FAE5")
C50 = rgb("ECFDF5")
INK = rgb("0F2F26")
MUTED = rgb("5B7A6F")
GOLD = rgb("D4A72C")
GOLD_BG = rgb("FFFBEB")
GOLD_LINE = rgb("F3E3B5")
WHITE = rgb("FFFFFF")
BG = rgb("F7FCFA")
CODE_BG = rgb("062B23")
CODE_LINE = rgb("0B5A45")
HL = rgb("A7F3D0")
HDR_FOOT = "شبکه‌های مغزی و تعادل نش · محمدرضا عباداله · ۴۰۳۲۳۱۱۵۱۳۲"

STUDENT = "محمدرضا عباداله"
STUDENT_ID = "40323115132"
REPO = "github.com/ebad84/gametheory-gtp-project"


# ---------------------------------------------------------------------------
# Low-level helpers
# ---------------------------------------------------------------------------
def add_shape(slide, kind, x, y, w, h, fill=None, line=None, line_w=1.0, radius=None):
    shp = slide.shapes.add_shape(kind, Inches(x), Inches(y), Inches(w), Inches(h))
    if radius is not None:
        try:
            shp.adjustments[0] = radius
        except Exception:
            pass
    if fill is None:
        shp.fill.background()
    else:
        shp.fill.solid()
        shp.fill.fore_color.rgb = fill
    if line is None:
        shp.line.fill.background()
    else:
        shp.line.color.rgb = line
        shp.line.width = Pt(line_w)
    try:
        shp.shadow.inherit = False
    except Exception:
        pass
    return shp


def _style_run(run, font, size, bold, color, italic=False):
    run.font.name = font
    run.font.size = Pt(size)
    run.font.bold = bool(bold)
    run.font.italic = bool(italic)
    run.font.color.rgb = color
    rPr = run._r.get_or_add_rPr()
    for tag in ("a:ea", "a:cs"):
        el = rPr.find(qn(tag))
        if el is None:
            el = OxmlElement(tag)
            rPr.append(el)
        el.set("typeface", font)


def _fill_tf(tf, items, defaults):
    tf.clear()
    if isinstance(items, str):
        items = [items]
    for idx, item in enumerate(items):
        if isinstance(item, str):
            item = {"text": item}
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        size = item.get("size", defaults.get("size", 14))
        color = item.get("color", defaults.get("color", INK))
        bold = item.get("bold", defaults.get("bold", False))
        font = item.get("font", defaults.get("font", FA))
        align = item.get("align", defaults.get("align", PP_ALIGN.RIGHT))
        rtl = item.get("rtl", defaults.get("rtl", True))
        p.alignment = align
        if rtl:
            try:
                p._p.get_or_add_pPr().set("rtl", "1")
            except Exception:
                pass
        p.line_spacing = item.get("line_spacing", defaults.get("line_spacing", 1.12))
        p.space_after = Pt(item.get("space_after", defaults.get("space_after", 3)))
        if item.get("space_before") is not None:
            p.space_before = Pt(item["space_before"])
        runs = item.get("runs")
        if runs is None:
            runs = [(item.get("text", ""), {})]
        for text, ov in runs:
            r = p.add_run()
            r.text = text
            _style_run(
                r,
                font=ov.get("font", font),
                size=ov.get("size", size),
                bold=ov.get("bold", bold),
                color=ov.get("color", color),
                italic=ov.get("italic", defaults.get("italic", False)),
            )


def add_text(
    slide, x, y, w, h, content, size=14, color=INK, bold=False, font=FA,
    align=PP_ALIGN.RIGHT, rtl=True, anchor=MSO_ANCHOR.TOP, line_spacing=1.12,
    space_after=3, ml=0.02, mt=0.02, mr=0.02, mb=0.02, italic=False,
):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.auto_size = MSO_AUTO_SIZE.NONE
    tf.vertical_anchor = anchor
    tf.margin_left = Inches(ml)
    tf.margin_right = Inches(mr)
    tf.margin_top = Inches(mt)
    tf.margin_bottom = Inches(mb)
    defaults = {
        "size": size, "color": color, "bold": bold, "font": font, "align": align,
        "rtl": rtl, "line_spacing": line_spacing, "space_after": space_after, "italic": italic,
    }
    _fill_tf(tf, content, defaults)
    return tb


def set_bg(slide, color):
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = color


def set_dark_bg(slide):
    set_bg(slide, C900)
    add_shape(slide, MSO_SHAPE.OVAL, -1.9, -1.8, 5.6, 5.6, fill=None, line=C800, line_w=2.0)
    add_shape(slide, MSO_SHAPE.OVAL, -0.6, -0.5, 3.0, 3.0, fill=None, line=C700, line_w=1.2)
    add_shape(slide, MSO_SHAPE.OVAL, 10.2, 4.6, 5.0, 5.0, fill=None, line=C800, line_w=2.5)
    add_shape(slide, MSO_SHAPE.OVAL, 11.8, 5.8, 2.6, 2.6, fill=None, line=C700, line_w=1.2)


def add_header(slide, kicker, title, page):
    set_bg(slide, WHITE)
    add_text(slide, M, 0.24, CW - 0.25, 0.28, kicker, size=10.5, color=C600, bold=True, space_after=0)
    add_text(slide, M, 0.48, CW - 0.28, 0.68, title, size=24, color=C900, bold=True, space_after=0, line_spacing=1.0)
    add_shape(slide, MSO_SHAPE.RECTANGLE, 12.69, 0.38, 0.07, 0.82, fill=C500)
    add_shape(slide, MSO_SHAPE.RECTANGLE, M, 1.26, CW, 0.014, fill=C100)
    add_text(slide, M, 7.12, 0.5, 0.22, f"{page:02d}", size=8.5, color=MUTED, align=PP_ALIGN.LEFT, rtl=False, space_after=0)
    add_text(slide, M + 0.7, 7.12, CW - 0.7, 0.22, HDR_FOOT, size=8.5, color=MUTED, space_after=0)


def add_footer_dark(slide, page):
    add_text(slide, M, 7.12, 0.5, 0.22, f"{page:02d}", size=8.5, color=C700, align=PP_ALIGN.LEFT, rtl=False, space_after=0)
    add_text(slide, M + 0.7, 7.12, CW - 0.7, 0.22, HDR_FOOT, size=8.5, color=C700, space_after=0)


def add_panel(slide, x, y, w, h, items, fill=C50, border=C100, accent=C500, radius=0.07,
              pl=0.14, pr=0.22, pt=0.14, pb=0.10):
    add_shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, x, y, w, h, fill=fill, line=border, line_w=1.0, radius=radius)
    if accent is not None:
        add_shape(slide, MSO_SHAPE.RECTANGLE, x + w - 0.085, y + 0.12, 0.06, h - 0.24, fill=accent)
    add_text(slide, x + pl, y + pt, w - pl - pr, h - pt - pb, items)


def add_card(slide, x, y, w, h, title=None, body=None, fill=C50, border=C100, accent=C500,
             title_color=C700, body_color=INK, title_size=15, body_size=11.2, align=PP_ALIGN.RIGHT,
             rtl=True, title_font=FA, body_font=FA, accent_bar=True):
    items = []
    if title:
        items.append({
            "text": title, "size": title_size, "bold": True, "color": title_color,
            "align": align, "rtl": rtl, "font": title_font, "space_after": 4, "line_spacing": 1.08,
        })
    if body is not None:
        if isinstance(body, str):
            body = [body]
        for b in body:
            if isinstance(b, str):
                items.append({
                    "text": b, "size": body_size, "color": body_color, "align": align,
                    "rtl": rtl, "font": body_font, "space_after": 3, "line_spacing": 1.12,
                })
            else:
                d = dict(b)
                d.setdefault("size", body_size)
                d.setdefault("color", body_color)
                d.setdefault("align", align)
                d.setdefault("rtl", rtl)
                d.setdefault("font", body_font)
                d.setdefault("space_after", 3)
                d.setdefault("line_spacing", 1.12)
                items.append(d)
    if not items:
        items = [""]
    add_panel(slide, x, y, w, h, items, fill=fill, border=border, accent=accent if accent_bar else None)


def add_kpi(slide, x, y, w, h, value, label, dark=True, value_size=24, label_size=10.5):
    fill = C800 if dark else WHITE
    border = C700 if dark else C100
    add_shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, x, y, w, h, fill=fill, line=border, line_w=1.0, radius=0.08)
    items = [
        {"text": value, "size": value_size, "bold": True, "color": C300 if dark else C700,
         "align": PP_ALIGN.CENTER, "rtl": False, "space_after": 2, "line_spacing": 1.0},
        {"text": label, "size": label_size, "color": C50 if dark else MUTED,
         "align": PP_ALIGN.CENTER, "rtl": True, "space_after": 0, "line_spacing": 1.05},
    ]
    add_text(slide, x + 0.08, y + 0.06, w - 0.16, h - 0.12, items, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, ml=0, mt=0, mr=0, mb=0)


def add_code_block(slide, x, y, w, h, lines, title=None, size=11.0, fill=CODE_BG, border=CODE_LINE):
    add_shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, x, y, w, h, fill=fill, line=border, line_w=1.0, radius=0.05)
    items = []
    if title:
        items.append({"text": title, "size": 9.5, "bold": True, "color": C300, "font": MONO,
                      "align": PP_ALIGN.LEFT, "rtl": False, "space_after": 4, "line_spacing": 1.0})
    for ln in lines:
        if isinstance(ln, tuple):
            txt, col = ln[0], ln[1]
        else:
            txt, col = ln, C100
        if txt == "":
            txt = " "
        items.append({"text": txt, "size": size, "color": col, "font": MONO,
                      "align": PP_ALIGN.LEFT, "rtl": False, "space_after": 1.0, "line_spacing": 1.08})
    add_text(slide, x + 0.17, y + 0.12, w - 0.30, h - 0.20, items, size=size, color=C100, font=MONO,
             align=PP_ALIGN.LEFT, rtl=False, line_spacing=1.08, space_after=1.0, ml=0, mt=0, mr=0, mb=0)


def add_table(slide, x, y, w, h, data, col_widths=None, header=True, font_size=10.5, header_size=10.5,
              align_cols=None, rtl_cols=None, highlight=None, bold_first_col=False, rtl=True, font=FA):
    rows = len(data)
    cols = len(data[0])
    shape = slide.shapes.add_table(rows, cols, Inches(x), Inches(y), Inches(w), Inches(h))
    tbl = shape.table
    try:
        tbl.first_row = False
        tbl.horz_banding = False
    except Exception:
        pass
    tblPr = shape._element.graphic.graphicData.tbl.tblPr
    for el in tblPr.findall(qn("a:tableStyleId")):
        el.text = "{2D5ABB26-0587-4C30-8999-92F81FD0307C}"
    if col_widths:
        tot = float(sum(col_widths))
        for i, cw in enumerate(col_widths):
            tbl.columns[i].width = Inches(w * cw / tot)
    row_h = h / rows
    for r in range(rows):
        tbl.rows[r].height = Inches(row_h)
    highlight = highlight or set()
    for r, row in enumerate(data):
        for c, val in enumerate(row):
            cell = tbl.cell(r, c)
            cell.margin_left = Inches(0.05)
            cell.margin_right = Inches(0.05)
            cell.margin_top = Inches(0.02)
            cell.margin_bottom = Inches(0.02)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            is_head = header and r == 0
            is_hl = (r, c) in highlight
            if is_head:
                fill = C700
            elif is_hl:
                fill = HL
            else:
                fill = C50 if r % 2 == 1 else WHITE
            cell.fill.solid()
            cell.fill.fore_color.rgb = fill
            col_align = align_cols[c] if align_cols else PP_ALIGN.CENTER
            col_rtl = rtl_cols[c] if rtl_cols else rtl
            item = {
                "text": str(val),
                "size": header_size if is_head else font_size,
                "bold": bool(is_head or is_hl or (bold_first_col and c == 0)),
                "color": WHITE if is_head else INK,
                "align": col_align,
                "rtl": col_rtl,
                "font": font,
                "space_after": 0,
                "line_spacing": 1.0,
            }
            cell.text_frame.word_wrap = True
            _fill_tf(cell.text_frame, [item], {
                "size": item["size"], "color": item["color"], "bold": item["bold"],
                "font": font, "align": col_align, "rtl": col_rtl,
                "line_spacing": 1.0, "space_after": 0,
            })


def add_notes(slide, text):
    slide.notes_slide.notes_text_frame.text = text


def make_atrophy_chart():
    rows = []
    with open(OUT / "node_atrophy.csv", newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            rows.append((row["node"], float(row["cohen_d_atrophy"])))
    rows.sort(key=lambda t: t[1], reverse=True)
    top = rows[:8][::-1]
    labels = [n for n, _ in top]
    vals = [v for _, v in top]

    fig = Figure(figsize=(7.2, 4.5), dpi=180)
    FigureCanvasAgg(fig)
    ax = fig.add_subplot(111)
    colors = ["#D4A72C" if v >= 0.84 else "#059669" for v in vals]
    ax.barh(range(len(top)), vals, color=colors, height=0.66)
    ax.set_yticks(range(len(top)))
    ax.set_yticklabels(labels, fontsize=9.0, color="#0F2F26")
    ax.set_xlim(0, 1.06)
    ax.set_xlabel("Cohen's d  (Control - Impaired)", fontsize=9.5, color="#0F2F26")
    ax.set_title("Top atrophy effect sizes", fontsize=12, color="#064E3B", loc="left", fontweight="bold")
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    ax.spines["left"].set_color("#A7D9C7")
    ax.spines["bottom"].set_color("#A7D9C7")
    ax.tick_params(axis="x", colors="#5B7A6F", labelsize=8.5)
    ax.tick_params(axis="y", length=0)
    ax.grid(axis="x", color="#D1FAE5", linewidth=0.8)
    ax.set_axisbelow(True)
    for i, v in enumerate(vals):
        ax.text(v + 0.012, i, f"{v:.3f}", va="center", fontsize=8.5, color="#0F2F26", fontweight="bold")
    fig.tight_layout(pad=0.6)
    buf = io.BytesIO()
    fig.savefig(buf, format="png", facecolor="white", bbox_inches="tight")
    buf.seek(0)
    return buf


# ---------------------------------------------------------------------------
# Slides
# ---------------------------------------------------------------------------
def slide01(slide):
    set_dark_bg(slide)
    add_shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, 8.25, 0.78, 4.53, 0.48, fill=C800, line=C500, line_w=1.0)
    add_text(slide, 8.25, 0.86, 4.53, 0.32, "پروژه پایانی · نظریه بازی‌ها و تحلیل گراف", size=10.5, color=C100,
             bold=True, align=PP_ALIGN.CENTER, space_after=0)
    add_text(slide, 1.6, 1.65, 11.1, 1.35, "شبکه‌های مغزی و تعادل نش", size=44, color=WHITE, bold=True,
             align=PP_ALIGN.RIGHT, anchor=MSO_ANCHOR.MIDDLE, space_after=0)
    add_shape(slide, MSO_SHAPE.RECTANGLE, 9.45, 3.10, 3.18, 0.07, fill=GOLD)
    add_text(slide, 2.0, 3.35, 10.7, 0.95,
             "از داده‌های MRI مطالعه OASIS تا گراف همبستگی و بازی شکار گوزن",
             size=18.5, color=C300, align=PP_ALIGN.RIGHT, space_after=0, line_spacing=1.1)
    meta = [
        ("۱۶۸", "گره مغزی"),
        ("۱۱۲۲", "یال در هر گراف"),
        ("۴۲۴", "سوژه MRI"),
        ("۲", "استراتژی: Stag / Hare"),
    ]
    x0, gap, w = 1.10, 0.18, 2.66
    for i, (val, lab) in enumerate(meta):
        add_kpi(slide, x0 + i * (w + gap), 4.80, w, 1.12, val, lab, dark=True, value_size=24, label_size=10.5)
    add_text(slide, 4.2, 6.33, 8.5, 0.36, f"{STUDENT} — {STUDENT_ID}", size=15, color=WHITE, bold=True, space_after=0)
    add_text(slide, 0.95, 6.36, 3.2, 0.32, REPO, size=9.5, color=C300, align=PP_ALIGN.LEFT, rtl=False, space_after=0)
    add_text(slide, 4.2, 6.75, 8.5, 0.30, "نظریه بازی‌ها و تحلیل گراف · نیم‌سال تحصیلی ۱۴۰۵", size=10.5, color=C300, space_after=0)
    add_footer_dark(slide, 1)
    add_notes(slide, "معرفی کوتاه: نام، شماره دانشجویی، موضوع پروژه و مسیر کلی ارائه.")


def slide02(slide):
    add_header(slide, "فهرست مطالب", "بخش‌های ارائه و زمان‌بندی", 2)
    items = [
        ("۰۱", "مقدمه و صورت پروژه", "بارم‌بندی، مثال پایه استاد و هدف ما", "۳ دقیقه"),
        ("۰۲", "داده‌ها و پاک‌سازی", "OASIS، CDR، حذف MR2 و ۱۶۸ گره", "۳ دقیقه"),
        ("۰۳", "فاز اول: گراف", "residual، FDR، گراف و فایل همسایگی", "۴.۵ دقیقه"),
        ("۰۴", "فاز دوم: بازی", "شکار گوزن، پرداخت، تعادل نش و جایگشت", "۶ دقیقه"),
        ("۰۵", "جمع‌بندی و تحویل", "محدودیت‌ها، کد، خروجی و ZIP نهایی", "۵.۵ دقیقه"),
    ]
    gap = 0.16
    w = (CW - 4 * gap) / 5
    for i, (num, title, desc, tm) in enumerate(items):
        x = M + i * (w + gap)
        add_shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, x, 1.70, w, 4.20, fill=C50, line=C100, line_w=1.0, radius=0.07)
        add_text(slide, x + 0.18, 1.86, w - 0.36, 0.55, num, size=26, color=C300, bold=True, align=PP_ALIGN.LEFT, rtl=False, space_after=0)
        add_text(slide, x + 0.18, 2.45, w - 0.36, 0.70, title, size=14.5, color=C900, bold=True, space_after=0, line_spacing=1.1)
        add_text(slide, x + 0.18, 3.25, w - 0.36, 1.55, desc, size=11.0, color=INK, space_after=0, line_spacing=1.2)
        add_shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, x + 0.18, 5.20, w - 0.36, 0.42, fill=C700, radius=0.25)
        add_text(slide, x + 0.20, 5.25, w - 0.40, 0.30, tm, size=10.5, color=WHITE, bold=True, align=PP_ALIGN.CENTER, space_after=0)
    add_shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, M, 6.12, CW, 0.60, fill=C800, radius=0.12)
    add_text(slide, M + 0.2, 6.22, CW - 0.4, 0.40,
             "تمرکز ارائه: توضیح منطق انتخاب‌ها، فرمول‌ها و کدها  ·  سقف مجاز ویدیو: ۳۰ دقیقه  ·  مدت این ارائه: حدود ۲۲ دقیقه",
             size=11.5, color=WHITE, bold=True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, space_after=0)
    add_notes(slide, "بخش‌های ارائه و بودجه زمانی هر بخش را معرفی کن.")


def slide03(slide):
    add_header(slide, "مقدمه", "صورت پروژه: چه چیزی و چند نمره؟", 3)
    data = [
        ["بخش", "شرح", "نمره"],
        ["فاز ۱", "انتخاب داده، تعریف گره/یال، استدلال و خلاقیت", "۱.۵"],
        ["فاز ۱", "صحت پیاده‌سازی، رسم گراف، فایل همسایگی", "۰.۷۵"],
        ["فاز ۲", "تعریف کامل ۴ مؤلفه بازی", "۱.۵"],
        ["فاز ۲", "ماتریس پرداخت و تعیین تعادل نش", "۱.۰"],
        ["فاز ۲", "کد پایتون و خروجی ساختاریافته CSV/JSON", "۰.۷۵"],
        ["ویدیو", "توضیح کامل و واضح، کمتر از ۳۰ دقیقه", "۱.۵"],
    ]
    add_table(slide, M, 1.55, 7.30, 4.20, data, col_widths=[1.0, 5.1, 1.2], font_size=10.5, header_size=11,
              align_cols=[PP_ALIGN.CENTER, PP_ALIGN.RIGHT, PP_ALIGN.CENTER], rtl_cols=[True, True, True], bold_first_col=True)
    add_card(slide, 8.08, 1.55, 4.70, 2.22, title="هشدار استاد درباره مثال پایه",
             body=["• ۴ ناحیه، ۲ بازیکن، r = 0.99 ساختگی",
                   "• مطلوبیت: U = r · I(s1 = s2)",
                   "• تعادل‌های H,H و L,L",
                   "• تحویل عین آن نمره بخش خلاقیت را صفر می‌کند"],
             fill=GOLD_BG, border=GOLD_LINE, accent=GOLD, title_color=C700, body_size=10.8, title_size=14.5)
    add_card(slide, 8.08, 3.95, 4.70, 1.80, title="نقشه ما برای فراتر رفتن",
             body=["• ۱۶۸ گره واقعی و دو گراف بالینی",
                   "• بازی چندنفره، پتانسیل و غیرخطی",
                   "• تحلیل بالینی همراه با آزمون جایگشت ۱۵۰ باره"],
             fill=C50, border=C100, accent=C500, title_color=C700, body_size=10.6, title_size=14.5)
    add_shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, M, 6.18, CW, 0.50, fill=C800, radius=0.12)
    add_text(slide, M + 0.2, 6.26, CW - 0.4, 0.34,
             "طبق دستورالعمل پروژه، استفاده از ابزارهای هوش مصنوعی مجاز است و همه کدها و نتایج راستی‌آزمایی شده‌اند.",
             size=11.0, color=WHITE, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, space_after=0)
    add_notes(slide, "بارم‌بندی و هشدار استاد درباره مثال ۴ گرهی؛ توضیح اینکه مدل ما چه تفاوتی دارد.")


def slide04(slide):
    add_header(slide, "معرفی کلی", "مسیر اجرای پروژه", 4)
    cards = [
        ("۱ · داده MRI", ["۴۲۴ سوژه OASIS", "CDR، Age، Sex، eTIV", "نتیجه: ۲۲۵ نمونه تحلیلی"]),
        ("۲ · گراف مغزی", ["۱۶۸ گره، ۱۱۲۲ یال", "وزن‌دار و علامت‌دار", "دو گراف: Control / Impaired"]),
        ("۳ · بازی شکار گوزن", ["۱۶۸ بازیکن", "Stag در برابر Hare", "مطلوبیت شبکه‌ای + آتروفی"]),
        ("۴ · تحلیل و تعادل", ["ماتریس پرداخت و تعادل نش", "جاروب η و آستانه p*", "آزمون جایگشت ۱۵۰ باره"]),
    ]
    gap = 0.20
    w = (CW - 3 * gap) / 4
    for i, (title, body) in enumerate(cards):
        add_card(slide, M + i * (w + gap), 1.55, w, 2.10, title=title, body=body,
                 fill=C50, border=C100, accent=C500, title_color=C700, title_size=14.5, body_size=10.8)
    ideas = [
        ("تصمیم ۱ · حذف مخدوش‌کننده‌ها", "اثر Age، Age²، Sex و eTIV پیش از محاسبه همبستگی با رگرسیون خطی حذف می‌شود."),
        ("تصمیم ۲ · آستانه آماری", "استفاده از تصحیح FDR (q < 0.05) و ۸٪ برتر |r| به جای آستانه ثابت ۰.۹۰ در مثال پیوست."),
        ("تصمیم ۳ · مدل بازی و آزمون", "تعریف یکپارچگی g_i بر پایه آتروفی و بررسی تفاوت دو گروه با آزمون جایگشت."),
    ]
    w3 = (CW - 2 * gap) / 3
    for i, (title, body) in enumerate(ideas):
        add_card(slide, M + i * (w3 + gap), 3.95, w3, 1.55, title=title, body=body,
                 fill=WHITE, border=C100, accent=C500, title_color=C700, title_size=13.5, body_size=10.7)
    add_shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, M, 5.80, CW, 0.65, fill=C800, radius=0.12)
    add_text(slide, M + 0.2, 5.90, CW - 0.4, 0.45,
             "خروجی نهایی: گراف، جدول پرداخت، تعادل نش، کد پایتون، خروجی JSON/CSV و ویدیوی توضیحی",
             size=12.5, color=WHITE, bold=True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, space_after=0)
    add_notes(slide, "خط لوله کلی پروژه و سه نوآوری اصلی در یک نگاه.")


def slide05(slide):
    add_header(slide, "۰۲ · داده‌ها", "داده‌های OASIS: از ۴۲۴ سوژه تا ۲۲۵ نمونه تحلیلی", 5)
    add_card(slide, M, 1.50, 6.10, 4.50, title="فایل‌های ورودی چه بودند؟",
             body=["• aseg.stats: ساختارهای زیرقشری و عمومی (۴۸ ردیف)",
                   "• lh/rh.aparc.a2005s.stats: اطلس ریزتر (~۷۷ ناحیه در هر نیمه)",
                   "• lh/rh.aparc.stats: اطلس درشت‌تر Desikan (۳۴ ناحیه)",
                   "• oasis_cross-sectional.csv: برچسب CDR، Age، Sex، eTIV",
                   "• *reliability*.xlsx: جدول تکرارپذیری اسکن، نه برچسب بیماری"],
             fill=C50, border=C100, accent=C500, title_color=C700, title_size=15, body_size=11.2)
    # funnel
    steps = [
        ("۴۲۴ سوژه خام", C800),
        ("۴۰۵ پس از حذف ۱۹ اسکن تکراری MR2", C700),
        ("۲۲۵ دارای برچسب CDR (حذف ۱۸۰ بدون برچسب)", C600),
    ]
    for i, (txt, col) in enumerate(steps):
        y = 1.50 + i * 0.92
        add_shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, 6.88, y, 5.90, 0.76, fill=col, radius=0.12)
        add_text(slide, 7.05, y + 0.17, 5.56, 0.42, txt, size=12.5, color=WHITE, bold=True,
                 align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, space_after=0)
    add_kpi(slide, 6.88, 4.30, 2.86, 1.15, "۱۳۲", "Control · CDR = 0", dark=False, value_size=24, label_size=10.5)
    add_kpi(slide, 9.92, 4.30, 2.86, 1.15, "۹۳", "Impaired · CDR ≥ 0.5", dark=False, value_size=24, label_size=10.5)
    add_shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, M, 6.15, CW, 0.58, fill=C50, line=C100, line_w=1.0, radius=0.12)
    add_text(slide, M + 0.2, 6.22, CW - 0.4, 0.42,
             "اسکن‌های MR2 تکرار تصویربرداری همان افراد هستند و حذف شدند تا استقلال نمونه‌ها حفظ شود.",
             size=10.8, color=INK, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, space_after=0)
    add_notes(slide, "معرفی فایل‌های OASIS، حذف اسکن تکراری، برچسب CDR و گروه‌بندی بالینی.")


def slide06(slide):
    add_header(slide, "۰۲ · داده‌ها", "گره‌ها و گروه‌های بالینی", 6)
    # equation boxes (fits cleanly inside [M, M+CW] = [0.55, 12.783])
    bw, opw = 3.75, 0.49
    x1 = M
    x2 = x1 + bw + opw
    x3 = x2 + bw + opw
    add_shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, x1, 1.55, bw, 1.25, fill=C800, radius=0.10)
    add_text(slide, x1 + 0.12, 1.66, bw - 0.24, 1.02, [
        {"text": "۱۵۴ ناحیه قشری", "size": 17, "bold": True, "color": WHITE, "align": PP_ALIGN.CENTER, "space_after": 2},
        {"text": "از اطلس ریزتر a2005s", "size": 11, "color": C300, "align": PP_ALIGN.CENTER, "space_after": 0},
    ], align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, ml=0, mt=0, mr=0, mb=0)
    add_text(slide, x1 + bw, 1.85, opw, 0.55, "+", size=28, color=C600, bold=True, align=PP_ALIGN.CENTER, rtl=False, space_after=0)
    add_shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, x2, 1.55, bw, 1.25, fill=C800, radius=0.10)
    add_text(slide, x2 + 0.12, 1.66, bw - 0.24, 1.02, [
        {"text": "۱۴ ساختار زیرقشری", "size": 17, "bold": True, "color": WHITE, "align": PP_ALIGN.CENTER, "space_after": 2},
        {"text": "۷ جفت از aseg.stats", "size": 11, "color": C300, "align": PP_ALIGN.CENTER, "space_after": 0},
    ], align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, ml=0, mt=0, mr=0, mb=0)
    add_text(slide, x2 + bw, 1.85, opw, 0.55, "=", size=28, color=C600, bold=True, align=PP_ALIGN.CENTER, rtl=False, space_after=0)
    add_shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, x3, 1.55, bw, 1.25, fill=GOLD, radius=0.10)
    add_text(slide, x3 + 0.12, 1.66, bw - 0.24, 1.02, [
        {"text": "۱۶۸ گره", "size": 20, "bold": True, "color": C900, "align": PP_ALIGN.CENTER, "space_after": 2},
        {"text": "شبکه نهایی فاز ۱", "size": 11, "color": C900, "align": PP_ALIGN.CENTER, "space_after": 0},
    ], align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, ml=0, mt=0, mr=0, mb=0)
    # group KPIs
    gap = 0.20
    w = (CW - 2 * gap) / 3
    add_kpi(slide, M, 3.10, w, 1.30, "Control · ۱۳۲ نفر", "CDR = 0 (سالم)", dark=False, value_size=19, label_size=11)
    add_kpi(slide, M + w + gap, 3.10, w, 1.30, "Impaired · ۹۳ نفر", "CDR ≥ 0.5 (زوال شناختی)", dark=False, value_size=19, label_size=11)
    add_kpi(slide, M + 2 * (w + gap), 3.10, w, 1.30, "بدون CDR · ۱۸۰ نفر", "کنار گذاشته شد", dark=False, value_size=19, label_size=11)
    add_card(slide, M, 4.80, CW, 1.75, title="ساختارهای زیرقشری (۷ جفت، هر دو نیمکره)",
             body=["Thalamus-Proper · Caudate · Putamen · Pallidum · Hippocampus · Amygdala · Accumbens-area",
                   "داده‌های ناموجود: lh_S_subcentral_ant در ۱۳ سوژه پس از حذف MR2 (۱۵ خام) و rh_S_paracentral در ۲ سوژه (مدیریت با NaN در همبستگی جفتی)",
                   "چرا این ۱۶۸ گره؟ مقیاس بزرگ‌تر از مثال استاد + حضور هیپوکامپ و آمیگدال مرتبط با آلزایمر"],
             fill=C50, border=C100, accent=C500, title_color=C700, title_size=13.5, body_size=10.6)
    add_notes(slide, "تعریف ۱۶۸ گره (۱۵۴ قشری + ۱۴ زیرقشری) و گروه‌بندی ۱۳۲/۹۳ بر اساس CDR.")


def slide07(slide):
    add_header(slide, "۰۳ · فاز اول", "فاز اول: گره و یال را چگونه تعریف کردیم؟", 7)
    cards = [
        ("گره (D1)", ["هر ناحیه مغزی یک گره", "۱۵۴ قشری + ۱۴ زیرقشری", "= ۱۶۸ گره"]),
        ("ویژگی (D2)", ["قشر: GrayVol", "زیرقشر: Volume_mm3", "ThickAvg ذخیره شد، در گراف اصلی نه"]),
        ("کنترل مخدوش‌کننده (D3)", ["رگرسیون روی Age، Age²، Sex و eTIV", "استفاده از residual به‌جای حجم خام", "حذف همبستگی کاذب"]),
        ("یال (D4)", ["همبستگی پیرسون residualها", "وزن یال = r", "علامت‌دار: مثبت / منفی"]),
    ]
    gap = 0.18
    w = (CW - 3 * gap) / 4
    for i, (title, body) in enumerate(cards):
        add_card(slide, M + i * (w + gap), 1.50, w, 2.65, title=title, body=body,
                 fill=C50, border=C100, accent=C500, title_color=C700, title_size=14.5, body_size=10.8)
    add_code_block(slide, M, 4.45, CW, 1.15, [
        "volume_i ~ 1 + Age + Age^2 + Sex + eTIV   ->   residual_i",
        "w_ij = corr(residual_i, residual_j)        (signed Pearson weight)",
    ], title="فرمول residualسازی و وزن یال", size=12.0)
    add_card(slide, M, 5.85, CW, 0.75, title=None,
             body=["چرا؟ حجم نواحی با اندازه سر و سن تغییر می‌کند؛ بدون residual همبستگی‌ها الکی بالا می‌شوند."],
             fill=C50, border=C100, accent=GOLD, title_size=13, body_size=11.2)
    add_notes(slide, "چهار تصمیم D1 تا D4: گره، ویژگی، residualسازی و یال علامت‌دار.")


def slide08(slide):
    add_header(slide, "۰۳ · فاز اول", "فاز اول: آستانه‌گذاری آماری و خروجی‌ها", 8)
    steps = [
        ("۱ · پارس", ["خواندن stats", "ادغام با برچسب CDR"]),
        ("۲ · پاک‌سازی", ["حذف ۱۹ اسکن MR2", "گروه‌بندی Control/Impaired"]),
        ("۳ · residual", ["Age، Age²، Sex، eTIV", "باقیمانده هر ناحیه"]),
        ("۴ · همبستگی", ["پیرسون جفتی", "p-value و تصحیح FDR"]),
        ("۵ · گراف", ["۸٪ برتر |r|", "خروجی و تصویر"]),
    ]
    gap = 0.15
    w = (CW - 4 * gap) / 5
    for i, (title, body) in enumerate(steps):
        add_card(slide, M + i * (w + gap), 1.50, w, 1.55, title=title, body=body,
                 fill=C50, border=C100, accent=C500, title_color=C700, title_size=13.5, body_size=10.0)
    add_card(slide, M, 3.35, 6.00, 1.70, title="شرط یال (تفاوت با |r| ≥ 0.90)",
             body=["q_FDR < 0.05   و   |r| در ۸٪ برتر",
                   "چگالی هدف ۸٪ معادل ۱۱۲۲ یال از ۱۴۰۲۸ جفت",
                   "آستانه معادل: Control 0.267 · Impaired 0.327"],
             fill=C50, border=C100, accent=GOLD, title_color=C700, title_size=14.0, body_size=10.8)
    add_card(slide, 6.78, 3.35, 6.00, 1.70, title="چرا دو گراف جدا؟",
             body=["Control و Impaired هر کدام گراف مستقل",
                   "اشتراک یال‌ها: ۳۴۳ (Jaccard ≈ ۰.۱۸)",
                   "مقایسه بالینی ممکن می‌شود"],
             fill=C50, border=C100, accent=C500, title_color=C700, title_size=14.0, body_size=10.8)
    outs = [
        ("خروجی اصلی", ["graph.png", "graph_neighbors.txt"]),
        ("خروجی پشتیبان", ["graph_impaired.png", "graph_neighbors_impaired.txt"]),
        ("جدول‌های تحلیلی", ["graph_edges.csv · graph_stats.json", "node_atrophy.csv · feature_table.csv"]),
    ]
    w3 = (CW - 2 * 0.20) / 3
    for i, (title, body) in enumerate(outs):
        add_card(slide, M + i * (w3 + 0.20), 5.35, w3, 1.50, title=title, body=body,
                 fill=WHITE, border=C100, accent=C500, title_color=C700, title_size=13.0, body_size=11.0)
    add_notes(slide, "خط لوله فاز اول، شرط FDR + چگالی ۸٪، دو گراف و خروجی‌های آن.")


def slide09(slide):
    add_header(slide, "۰۳ · فاز اول", "فاز اول: نتیجه گراف‌ها", 9)
    kpis = [
        ("۱۶۸", "گره مغزی"),
        ("۱۱۲۲", "یال در هر گراف"),
        ("۱۳.۳۶", "میانگین درجه"),
        ("۳۴۳", "یال مشترک دو گراف"),
    ]
    gap = 0.20
    w = (CW - 3 * gap) / 4
    for i, (val, lab) in enumerate(kpis):
        add_kpi(slide, M + i * (w + gap), 1.50, w, 1.05, val, lab, dark=True, value_size=23, label_size=10.2)
    data = [
        ["شاخص", "Control", "Impaired"],
        ["تعداد سوژه", "۱۳۲", "۹۳"],
        ["تعداد یال", "۱۱۲۲", "۱۱۲۲"],
        ["یال مثبت / منفی", "۱۱۲۰ / ۲", "۱۱۲۰ / ۲"],
        ["آستانه |r|", "۰.۲۶۷", "۰.۳۲۷"],
        ["گره ایزوله", "۳", "۳"],
        ["میانگین درجه", "۱۳.۳۵۷", "۱۳.۳۵۷"],
        ["ضریب خوشه‌بندی", "۰.۳۱۴", "۰.۳۲۲"],
        ["بزرگ‌ترین مؤلفه", "۱۶۵", "۱۶۵"],
    ]
    add_table(slide, M, 2.82, 7.35, 3.72, data, col_widths=[3.0, 2.15, 2.15], font_size=10.4, header_size=10.8,
              align_cols=[PP_ALIGN.RIGHT, PP_ALIGN.CENTER, PP_ALIGN.CENTER], rtl_cols=[True, False, False])
    notes = [
        ("یال‌های معنادار FDR", "تعداد جفت‌های معنادار: Control برابر ۱۶۹۵ و Impaired برابر ۲۲۰۷؛ از میان آن‌ها ۸٪ برتر نگه داشته شد."),
        ("تعداد یال‌های منفی", "در هر گراف فقط ۲ یال از ۱۱۲۲ یال منفی است؛ بنابراین بخش رقابت در داده وزن کمی دارد."),
        ("علت آستانه بالاتر Impaired", "نمونه ۹۳ نفره نویز همبستگی بیشتری دارد و قدرمطلق همبستگی‌ها بزرگ‌تر می‌شود."),
    ]
    for i, (title, body) in enumerate(notes):
        add_card(slide, 8.10, 2.82 + i * 1.27, 4.68, 1.17, title=title, body=body,
                 fill=C50, border=C100, accent=C500 if i != 1 else GOLD,
                 title_color=C700, title_size=12.5, body_size=10.0)
    add_text(slide, M, 6.62, CW, 0.30,
             "این شبکه هم‌تغییری ساختاری بین افراد را نشان می‌دهد و معادل اتصال عملکردی مستقیم نیست.",
             size=10.2, color=MUTED, align=PP_ALIGN.CENTER, space_after=0)
    add_notes(slide, "آمار گراف‌ها، تفاوت آستانه دو گروه و محدودیت ۲ یال منفی.")


def slide10(slide):
    add_header(slide, "۰۳ · فاز اول", "گراف Control: تصویر و فایل همسایگی", 10)
    add_shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, M, 1.45, 6.90, 5.42, fill=WHITE, line=C100, line_w=1.0, radius=0.05)
    add_picture_path = OUT / "graph.png"
    # square-ish image fitted into the left card
    slide.shapes.add_picture(str(add_picture_path), Inches(1.52), Inches(1.55), height=Inches(4.95))
    add_text(slide, 0.75, 6.52, 6.5, 0.28, "گراف Control · رنگ = لوب/زیرقشر · اندازه گره = درجه",
             size=9.5, color=MUTED, align=PP_ALIGN.CENTER, space_after=0)
    add_card(slide, 7.65, 1.45, 5.13, 2.95, title="راهنمای خواندن تصویر",
             body=["• رنگ گره: لوب یا ساختار زیرقشری",
                   "• اندازه گره متناسب با درجه (تعداد همسایه)",
                   "• یال سبز r > 0 و قرمز r < 0 (فقط ۲ منفی)",
                   "• ۳ گره ایزوله با no neighbor",
                   "• نسخه Impaired: outputs/graph_impaired.png"],
             fill=C50, border=C100, accent=C500, title_color=C700, title_size=14.0, body_size=10.5)
    add_code_block(slide, 7.65, 4.60, 5.13, 2.27, [
        "lh_G_cingulate-Isthmus: lh_S_calcarine,",
        "  rh_G_cingulate-Isthmus, rh_S_parieto_occipital",
        "lh_G_subcallosal: no neighbor",
        "...  (168 lines, one line per node)",
    ], title="graph_neighbors.txt (نمونه)", size=8.1)
    add_notes(slide, "نمایش تصویر گراف Control، راهنمای رنگ/اندازه و نمونه فایل همسایگی ۱۶۸ خطی.")


def slide11(slide):
    add_header(slide, "۰۳ · فاز اول", "تحلیل آتروفی نواحی مغزی", 11)
    add_shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, M, 1.50, 6.50, 4.55, fill=WHITE, line=C100, line_w=1.0, radius=0.05)
    buf = make_atrophy_chart()
    slide.shapes.add_picture(buf, Inches(0.72), Inches(1.70), width=Inches(6.16))
    add_card(slide, 7.28, 1.50, 5.50, 4.55, title="چه چیزی دیدیم؟",
             body=["• بیشترین آتروفی: هیپوکامپ راست (d = 0.93)، آمیگدال راست (0.915)، هیپوکامپ چپ (0.864)",
                   "• پاراهیپوکامپ راست (0.862) و آمیگدال چپ (0.84) در رده‌های بعدی",
                   "• d = اندازه اثر Cohen's d از residualهای تعدیل‌شده (Control − Impaired)",
                   "• الگو با نواحی درگیر در آلزایمر هم‌خوان است",
                   "• همین نواحی در بازی فاز ۲ یکپارچگی کمتر (هزینه بیشتر) می‌گیرند"],
             fill=C50, border=C100, accent=C500, title_color=C700, title_size=14.5, body_size=10.7)
    add_card(slide, M, 6.26, 6.05, 0.68, title=None,
             body=["روش محاسبه: d از residualهای تعدیل‌شده بین دو گروه"],
             fill=C50, border=C100, accent=GOLD, body_size=10.2)
    add_card(slide, 6.73, 6.26, 6.05, 0.68, title=None,
             body=["یادآوری: همبستگی بین‌فردی معادل اتصال عملکردی نیست · تعداد یال‌های منفی در هر گروه ۲ است"],
             fill=GOLD_BG, border=GOLD_LINE, accent=GOLD, body_size=10.2)
    add_notes(slide, "نمودار آتروفی هشت ناحیه برتر و پیوند آن با آلزایمر؛ تأکید بر هشدارها.")


def slide12(slide):
    add_header(slide, "۰۳ · فاز اول", "فاز اول در کد و خروجی‌ها", 12)
    add_code_block(slide, M, 1.50, 6.80, 4.95, [
        "common.py",
        "  parse_stats_table()   # read rows using # ColHeaders",
        "  load_features()       # 168 region columns per subject",
        "  load_labels()         # CDR, Age, Sex, eTIV",
        "",
        "phase1.py",
        "  design(), residualize()   # remove Age, Age^2, Sex, eTIV",
        "  pairwise_corr()           # Pearson r with NaN mask",
        "  bh_fdr(), build_edges()   # q<0.05 + top 8% |r|",
        "  make_graph(), write_neighbors(), draw_graph()",
        "",
        "$ python code/phase1.py --data-dir data",
    ], title="هسته کد فاز اول", size=10.8)
    add_card(slide, 7.55, 1.50, 5.23, 2.20, title="خروجی‌های اصلی (تحویل)",
             body=["graph.png", "graph_neighbors.txt"],
             fill=C800, border=C700, accent=GOLD, title_color=C300, body_color=WHITE, title_size=14.5, body_size=13.0)
    add_card(slide, 7.55, 3.90, 5.23, 2.55, title="خروجی‌های پشتیبان",
             body=["graph_impaired.png", "graph_neighbors_impaired.txt", "graph_edges.csv · graph_stats.json", "node_atrophy.csv · feature_table.csv"],
             fill=C50, border=C100, accent=C500, title_color=C700, title_size=14.0, body_size=10.8)
    add_notes(slide, "معرفی توابع کلیدی common.py و phase1.py و خروجی‌های اصلی و پشتیبان.")


def slide13(slide):
    add_header(slide, "۰۴ · فاز دوم", "فاز دوم: چرا بازی «شکار گوزن»؟", 13)
    add_card(slide, M, 1.50, 5.90, 1.95, title="Stag · گوزن",
             body=["تکیه بر شبکه و همسایگان", "پاداش بزرگ، ولی فقط اگر همسایگان هم Stag بزنند", "u_i(Stag) = Σ A_ij s_j"],
             fill=C800, border=C700, accent=GOLD, title_color=C300, body_color=C50, title_size=17, body_size=11.2)
    add_card(slide, M, 3.65, 5.90, 1.95, title="Hare · خرگوش",
             body=["مستقل و امن عمل می‌کند", "پرداخت تضمینی h در هر شرایطی", "u_i(Hare) = h"],
             fill=GOLD_BG, border=GOLD_LINE, accent=GOLD, title_color=C700, body_color=INK, title_size=17, body_size=11.2)
    data = [
        ["ویژگی", "مثال استاد", "مدل ما"],
        ["داده", "۴ ناحیه ساختگی", "۱۶۸ گره واقعی OASIS"],
        ["بازیکنان", "۲", "۱۶۸ (کانونی: ۲ و ۴)"],
        ["استراتژی", "H / L", "Stag / Hare"],
        ["مطلوبیت", "r · I(s1 = s2)", "h و Σ A_ij s_j"],
        ["تعادل‌ها", "دو تعادل هم‌ارز", "دو تعادل با ماهیت متفاوت"],
        ["سؤال اصلی", "الگوی هماهنگی", "کدام تعادل انتخاب می‌شود؟"],
    ]
    add_table(slide, 6.75, 1.50, 6.03, 3.70, data, col_widths=[1.15, 2.2, 2.45], font_size=9.6, header_size=10.2,
              align_cols=[PP_ALIGN.RIGHT, PP_ALIGN.CENTER, PP_ALIGN.CENTER], rtl_cols=[True, True, True], bold_first_col=True)
    add_card(slide, M, 5.82, CW, 0.98, title=None,
             body=["مدل سه‌سطحی قبلی (Low/Mid/High با هزینه آتروفی) در code/baseline_levels.py به‌عنوان مدل پایه برای مقایسه نگه داشته شد.",
                   "شکار گوزن سؤال جدیدی می‌سازد: انتخاب بین تعادل پرسود ولی پرریسک و تعادل امن ولی کم‌سود."],
             fill=C50, border=C100, accent=C500, body_size=10.8)
    add_notes(slide, "داستان Stag/Hare، تفاوت با مثال استاد و اینکه مدل سه‌سطحی قبلی به baseline منتقل شد.")


def slide14(slide):
    add_header(slide, "۰۴ · فاز دوم", "فاز دوم: چهار مؤلفه بازی", 14)
    cards = [
        ("۱ · بازیکنان (Players)", ["هر ۱۶۸ ناحیه مغزی؛ همان گره‌های فاز ۱", "جدول پرداخت کانونی: زوج هیپوکامپ چپ و راست", "زیربازی ۴ نفره لیمبیک: هیپوکامپ‌ها + آمیگدال‌ها"]),
        ("۲ · استراتژی‌ها (Strategies)", ["Stag: تکیه بر شبکه و همسایگان", "Hare: مستقل و امن", "هر بازیکن دو انتخاب دارد (مجموعاً ۲^۱۶۸ پروفایل)"]),
        ("۳ · پیامدها (Outcomes)", ["هر پروفایل s بردار پرداخت (u₁ تا u₁₆₈) را مشخص می‌کند", "ائتلاف گوزن: {i : s_i = Stag}", "پتانسیل Φ برای تحلیل و محاسبه"]),
        ("۴ · مطلوبیت (Utility)", ["u_i(Hare) = h", "u_i(Stag) = Σ_j A_ij s_j", "A_ij = w_ij · g_i · g_j"]),
    ]
    w = (CW - 0.18) / 2
    pos = [(M, 1.50), (M + w + 0.18, 1.50), (M, 3.47), (M + w + 0.18, 3.47)]
    for (title, body), (x, y) in zip(cards, pos):
        add_card(slide, x, y, w, 1.82, title=title, body=body,
                 fill=C50, border=C100, accent=C500, title_color=C700, title_size=14.0, body_size=10.8)
    add_code_block(slide, M, 5.50, CW, 0.85,
                   ["u_i(Hare) = h        u_i(Stag) = Σ_j A_ij · s_j        A_ij = w_ij · g_i · g_j"],
                   size=13.0)
    add_notes(slide, "چهار مؤلفه بازی: بازیکنان، استراتژی‌ها، پیامدها و مطلوبیت با فرمول‌ها.")


def slide15(slide):
    add_header(slide, "۰۴ · فاز دوم", "مطلوبیت شبکه‌ای و بازی پتانسیل دقیق", 15)
    add_code_block(slide, M, 1.50, CW, 1.20, [
        "u_i(Hare) = h",
        "u_i(Stag) = Σ_{j ∈ N(i)} A_ij · s_j        A_ij = w_ij · g_i · g_j",
    ], title="توابع مطلوبیت", size=12.2)
    cards = [
        ("w_ij · وزن یال", ["همبستگی مثبت یال از فاز ۱", "هم‌مقیاس‌شده بین دو گروه", "قدرت یال‌های منفی حذف شد"]),
        ("g_i · یکپارچگی", ["g_i = 1 − φ · d_i⁺ / max(d⁺)", "φ = 0.5 · یکسان برای هر دو گروه", "تا تفاوت‌ها صرفاً از توپولوژی باشد"]),
        ("h · سود امن", ["h = η × median_i Σ_j A_ij (Control)", "η = 0.4", "h شبکه ≈ 1.0238"]),
    ]
    gap = 0.20
    w = (CW - 2 * gap) / 3
    for i, (title, body) in enumerate(cards):
        add_card(slide, M + i * (w + gap), 2.95, w, 1.60, title=title, body=body,
                 fill=C50, border=C100, accent=C500, title_color=C700, title_size=13.5, body_size=10.5)
    add_panel(slide, M, 4.75, CW, 1.95, [
        {"text": "بازی پتانسیل دقیق", "size": 15, "bold": True, "color": C300, "align": PP_ALIGN.RIGHT, "rtl": True, "space_after": 4},
        {"text": "Φ(s) = ½ sᵀ A s − h Σ s", "size": 14, "bold": True, "color": WHITE, "align": PP_ALIGN.LEFT, "rtl": False, "font": MONO, "space_after": 3},
        {"text": "چون بازی پتانسیل دقیق دارد، تعادل نش خالص وجود دارد و پویایی بهترین پاسخ همگرا می‌شود.", "size": 11.8, "color": C50, "align": PP_ALIGN.RIGHT, "rtl": True, "space_after": 3},
        {"text": "تست عددی اتحاد پتانسیل:  max |Δu_i − ΔΦ| = 3.997e-14", "size": 11.2, "color": C300, "align": PP_ALIGN.RIGHT, "rtl": True},
    ], fill=C800, border=C700, accent=GOLD)
    add_notes(slide, "توضیح A_ij، یکپارچگی وابسته به آتروفی، h و اثبات بازی پتانسیل دقیق.")


def slide16(slide):
    add_header(slide, "۰۴ · فاز دوم", "ماتریس پرداخت زوج هیپوکامپ (HL × HR)", 16)
    add_text(slide, M, 1.38, CW, 0.28,
             "واحد پرداخت: Stag-Stag در Control = ۱  ·  h = ۰.۴  ·  خانه سبز = تعادل خالص نش",
             size=10.5, color=MUTED, align=PP_ALIGN.CENTER, space_after=0)
    add_text(slide, M, 1.72, 5.95, 0.30, "Control (CDR = 0)", size=12.5, color=C700, bold=True, align=PP_ALIGN.CENTER, space_after=0)
    add_text(slide, 6.83, 1.72, 5.95, 0.30, "Impaired (CDR ≥ 0.5)", size=12.5, color=C700, bold=True, align=PP_ALIGN.CENTER, space_after=0)
    ctrl = [
        ["HL ↓ / HR →", "Stag", "Hare"],
        ["Stag", "(1 , 1)", "(0 , 0.4)"],
        ["Hare", "(0.4 , 0)", "(0.4 , 0.4)"],
    ]
    imp = [
        ["HL ↓ / HR →", "Stag", "Hare"],
        ["Stag", "(0.8794 , 0.8794)", "(0 , 0.4)"],
        ["Hare", "(0.4 , 0)", "(0.4 , 0.4)"],
    ]
    add_table(slide, M, 2.08, 5.95, 2.00, ctrl, col_widths=[1.8, 2.05, 2.05], font_size=11.0, header_size=11.0,
              highlight={(1, 1), (2, 2)}, rtl=False)
    add_table(slide, 6.83, 2.08, 5.95, 2.00, imp, col_widths=[1.8, 2.05, 2.05], font_size=11.0, header_size=11.0,
              highlight={(1, 1), (2, 2)}, rtl=False)
    kpis = [
        ("۲", "تعادل خالص: (S,S) و (H,H)", 22),
        ("0.400 / 0.455", "تعادل مختلط p* در Control / Impaired", 19),
        ("0.600 / 0.479", "افت انحراف از (S,S)", 19),
        ("0.400 / 0.400", "افت انحراف از (H,H)", 19),
    ]
    gap = 0.18
    w = (CW - 3 * gap) / 4
    for i, (val, lab, vs) in enumerate(kpis):
        add_kpi(slide, M + i * (w + gap), 4.42, w, 1.18, val, lab, dark=True, value_size=vs, label_size=9.8)
    add_card(slide, M, 5.88, CW, 0.80, title=None,
             body=["p* = حداقل احتمال لازم برای Stag زدن: Control ۴۰٪ و Impaired ۴۵.۵٪ · بررسی بی‌تفاوتی تعادل مختلط: خطای صفر",
                   "Stag-Stag در هر دو گروه هم پرداخت‌غالب (1 > 0.4) و هم ریسک‌غالب (افت انحراف بیشتر) است."],
             fill=C50, border=C100, accent=C500, body_size=10.5)
    add_notes(slide, "خواندن دو جدول ۲×۲، تعادل‌های خالص، تعادل مختلط و ریسک‌غالب/پرداخت‌غالب.")


def slide17(slide):
    add_header(slide, "۰۴ · فاز دوم", "انتخاب تعادل: پرداخت‌غالب در برابر ریسک‌غالب", 17)
    add_card(slide, M, 1.50, 6.05, 1.65, title="پرداخت‌غالب (Payoff Dominant)",
             body=["تعادلی که برای همه بازیکنان بهتر از گزینه دیگر است", "Stag-Stag (پرداخت 1 در برابر 0.4) در هر دو گروه پرداخت‌غالب است"],
             fill=C50, border=C100, accent=C500, title_color=C700, title_size=14.0, body_size=10.8)
    add_card(slide, M, 3.33, 6.05, 1.65, title="ریسک‌غالب (Risk Dominant)",
             body=["تعادلی که انحراف یک‌جانبه از آن پرهزینه‌تر است", "افت انحراف در Control برابر 0.6 و در Impaired برابر 0.4794 (هر دو بیشتر از 0.4)، پس Stag-Stag ریسک‌غالب است"],
             fill=C50, border=C100, accent=C500, title_color=C700, title_size=14.0, body_size=10.8)
    add_shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, 6.82, 1.50, 5.96, 3.48, fill=C50, line=C100, line_w=1.0, radius=0.07)
    add_shape(slide, MSO_SHAPE.RECTANGLE, 12.695, 1.62, 0.06, 3.24, fill=C500)
    add_text(slide, 7.00, 1.62, 5.55, 0.35, "افت انحراف (هرچه بیشتر، ریسک‌غالب‌تر)", size=13.0, color=C700, bold=True, space_after=0)
    bars = [
        ("Control · (S,S)", 0.600, C600),
        ("Control · (H,H)", 0.400, C300),
        ("Impaired · (S,S)", 0.479, C600),
        ("Impaired · (H,H)", 0.400, C300),
    ]
    for i, (label, val, col) in enumerate(bars):
        y = 2.18 + i * 0.62
        add_text(slide, 7.00, y - 0.04, 1.85, 0.30, label, size=10.2, color=INK, bold=True, space_after=0)
        add_shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, 8.95, y, 2.15, 0.26, fill=C100, radius=0.35)
        add_shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, 8.95, y, 2.15 * (val / 0.65), 0.26, fill=col, radius=0.35)
        add_text(slide, 11.18, y - 0.03, 0.85, 0.30, f"{val:.3f}", size=10.2, color=C900, bold=True, align=PP_ALIGN.LEFT, rtl=False, space_after=0)
    add_card(slide, M, 5.15, CW, 1.55, title="آستانه باور p* و نقطه چرخش با η",
             body=["• انتخاب Stag فقط وقتی می‌ارزد که احتمال Stag زدن طرف مقابل از p* بیشتر باشد (Control: 0.40 · Impaired: 0.455)",
                   "• با بزرگ‌شدن سود امن η، تعادل ریسک‌غالب از Stag-Stag به Hare-Hare می‌پرد: Impaired برای η > 0.44 و Control برای η > 0.50"],
             fill=WHITE, border=C100, accent=C500, title_color=C700, title_size=13.5, body_size=10.5)
    add_notes(slide, "تفاوت پرداخت‌غالب و ریسک‌غالب، مقایسه افت انحراف دو گروه و آستانه باور p*.")


def slide18(slide):
    add_header(slide, "۰۴ · فاز دوم", "زیربازی ۴ نفره لیمبیک: ۱۶ پروفایل", 18)
    pills = ["HL · هیپوکامپ چپ", "HR · هیپوکامپ راست", "LA · آمیگدال چپ", "RA · آمیگدال راست"]
    gap = 0.16
    w = (CW - 3 * gap) / 4
    for i, p in enumerate(pills):
        add_shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, M + i * (w + gap), 1.42, w, 0.42, fill=C50, line=C100, line_w=1.0, radius=0.35)
        add_text(slide, M + i * (w + gap) + 0.05, 1.46, w - 0.10, 0.34, p, size=10.5, color=C700, bold=True,
                 align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, space_after=0)
    data = [
        ["گروه", "تعادل خالص", "پرداخت‌های SSSS (HL, HR, LA, RA)", "پتانسیل SSSS", "HHHH (HL, HR, LA, RA)", "پتانسیل HHHH"],
        ["Control", "SSSS و HHHH", "(0.9862, 1.0138, 0.8832, 1.0139)", "0.3486", "(0.4, 0.4, 0.4, 0.4)", "0"],
        ["Impaired", "SSSS و HHHH", "(1.1914, 1.0952, 1.1887, 1.0431)", "0.6592", "(0.4, 0.4, 0.4, 0.4)", "0"],
    ]
    add_table(slide, M, 2.08, CW, 3.15, data, col_widths=[1.05, 1.45, 3.15, 1.15, 2.55, 1.15], font_size=9.9, header_size=9.7,
              align_cols=[PP_ALIGN.CENTER, PP_ALIGN.CENTER, PP_ALIGN.CENTER, PP_ALIGN.CENTER, PP_ALIGN.CENTER, PP_ALIGN.CENTER],
              rtl_cols=[True, True, False, False, False, False], highlight={(1, 3), (2, 3)})
    cards = [
        ("بررسی کامل", "همه ۱۶ پروفایل شمارش شدند؛ تعادل‌ها با انحراف یک‌جانبه تأیید شدند."),
        ("SSSS", "در هر دو گروه تعادل و بیشینه پتانسیل است (Control 0.3486 · Impaired 0.6592)."),
        ("HHHH", "تعادل امن با پرداخت 0.4 برای همه، ولی پتانسیل صفر؛ همان الگوی شکار گوزن."),
    ]
    w3 = (CW - 2 * 0.20) / 3
    for i, (title, body) in enumerate(cards):
        add_card(slide, M + i * (w3 + 0.20), 5.50, w3, 1.30, title=title, body=body,
                 fill=C50, border=C100, accent=C500, title_color=C700, title_size=13.2, body_size=10.2)
    add_notes(slide, "زیربازی چهارنفره لیمبیک: دو تعادل SSSS و HHHH و برتری پتانسیل SSSS.")


def slide19(slide):
    add_header(slide, "۰۴ · فاز دوم", "تعادل روی کل شبکه: ۱۶۸ بازیکن", 19)
    kpis = [
        ("۱۳۴ / ۱۴۱", "بزرگ‌ترین ائتلاف Stag (Control / Impaired)", 21),
        ("۸ / ۱۵", "تعادل متمایز از ۳۰۰ شروع تصادفی", 22),
        ("۱۲۴ / ۱۳۲", "میانگین اندازه ائتلاف", 21),
        ("۰٪", "رسیدن شروع‌های تصادفی به بزرگ‌ترین تعادل", 22),
    ]
    gap = 0.18
    w = (CW - 3 * gap) / 4
    for i, (val, lab, vs) in enumerate(kpis):
        add_kpi(slide, M + i * (w + gap), 1.50, w, 1.05, val, lab, dark=True, value_size=vs, label_size=9.6)
    data = [
        ["شاخص", "Control", "Impaired"],
        ["بزرگ‌ترین ائتلاف Stag", "۱۳۴", "۱۴۱"],
        ["تعادل‌های متمایز (۳۰۰ شروع)", "۸", "۱۵"],
        ["بهترین اندازه از شروع تصادفی", "۱۲۷", "۱۳۵"],
        ["همه Hare / همه Stag تعادل؟", "بله / خیر", "بله / خیر"],
        ["h شبکه", "۱.۰۲۳۸", "۱.۰۲۳۸"],
    ]
    add_table(slide, M, 2.82, 7.20, 2.85, data, col_widths=[3.2, 2.0, 2.0], font_size=10.3, header_size=10.7,
              align_cols=[PP_ALIGN.RIGHT, PP_ALIGN.CENTER, PP_ALIGN.CENTER], rtl_cols=[True, True, True])
    add_card(slide, 7.95, 2.82, 4.83, 1.35, title="چه کسی بیرون می‌ماند؟",
             body=["عامل اصلی خروج، کم‌ارتباطی در گراف است", "Control: ۳۴ بیرون (d=۰.۱۹۵) · Impaired: ۲۷ بیرون (d=۰.۲۱۴)", "هر دو هیپوکامپ در ائتلاف می‌مانند"],
             fill=C50, border=C100, accent=C500, title_color=C700, title_size=12.5, body_size=9.8)
    add_card(slide, 7.95, 4.32, 4.83, 1.35, title="بزرگ‌ترین تعادل در برابر بیشینه پتانسیل",
             body=["بزرگ‌ترین از تکرار یکنوا از حالت همه Stag", "هیچ‌کدام از ۳۰۰ شروع به آن نرسیدند", "پس اندازه و پتانسیل دو مفهوم جدا هستند"],
             fill=C50, border=C100, accent=GOLD, title_color=C700, title_size=12.5, body_size=9.8)
    add_text(slide, M, 5.95, CW, 0.60,
             "همه ۸/۱۵ تعادل با بررسی انحراف یک‌جانبه تأیید شدند؛ «همه Hare» همیشه تعادل است و «همه Stag» نیست.",
             size=10.5, color=INK, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, space_after=0)
    add_notes(slide, "نتایج تعادل کل شبکه و تفاوت بزرگ‌ترین ائتلاف با تعادل‌های حاصل از شروع تصادفی.")


def slide20(slide):
    add_header(slide, "۰۴ · فاز دوم", "حساسیت به سود امن η و فروپاشی ناگهانی", 20)
    add_shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, M, 1.45, 8.05, 3.95, fill=WHITE, line=C100, line_w=1.0, radius=0.05)
    slide.shapes.add_picture(str(OUT / "stag_hunt_summary.png"), Inches(0.72), Inches(1.60), width=Inches(7.70))
    add_text(slide, 0.75, 5.11, 7.65, 0.25,
             "چپ: اندازه بزرگ‌ترین ائتلاف · راست: آستانه باور p* برای زوج هیپوکامپ",
             size=9.3, color=MUTED, align=PP_ALIGN.CENTER, space_after=0)
    add_card(slide, 8.80, 1.45, 3.98, 3.95, title="خواندن نمودار",
             body=["• نمودار چپ: اندازه بزرگ‌ترین ائتلاف Stag با افزایش η کوچک‌تر می‌شود",
                   "• نمودار راست: بالای p*=۰.۵ تعادل Hare-Hare ریسک‌غالب و بالای η=۰.۸۷۹ (p*=۱) تعادل Stag-Stag در Impaired حذف می‌شود",
                   "• η = 0.4 انتخاب مدل است؛ جاروب کامل در coalition_sweep.csv"],
             fill=C50, border=C100, accent=C500, title_color=C700, title_size=13.5, body_size=10.4)
    notes = [
        ("فروپاشی ناگهانی Impaired", "برای η ≥ 0.85 ائتلاف یک‌باره به صفر می‌رسد."),
        ("Control در η = 0.85", "۷۶ ناحیه در ائتلاف باقی می‌ماند."),
        ("پارامترهای مدل", "η = 0.4 · φ = 0.5 · چگالی ۸٪ · FDR ۰.۰۵"),
    ]
    w3 = (CW - 2 * 0.20) / 3
    for i, (title, body) in enumerate(notes):
        add_card(slide, M + i * (w3 + 0.20), 5.65, w3, 1.15, title=title, body=body,
                 fill=C50, border=C100, accent=GOLD if i == 0 else C500, title_color=C700, title_size=12.8, body_size=10.2)
    add_notes(slide, "جاروب η: کاهش ائتلاف با افزایش سود امن و فروپاشی ناگهانی گروه Impaired در η ≥ 0.85.")


def slide21(slide):
    add_header(slide, "۰۴ · فاز دوم", "آزمون جایگشت: آیا تفاوت دو گروه واقعی است؟", 21)
    kpis = [
        ("۱۵۰", "بار بر زدن تصادفی برچسب‌ها", 28),
        ("−۷", "تفاوت اندازه ائتلاف (Control − Impaired) · p = 0.58", 28),
        ("۰.۰۲۴", "تفاوت جفت‌شدگی هیپوکامپ‌ها · p = 0.68", 26),
    ]
    gap = 0.20
    w = (CW - 2 * gap) / 3
    for i, (val, lab, vs) in enumerate(kpis):
        add_kpi(slide, M + i * (w + gap), 1.50, w, 1.45, val, lab, dark=True, value_size=vs, label_size=10.2)
    add_card(slide, M, 3.15, CW, 0.80, title=None,
             body=["در هر جایگشت، برچسب‌های Control و Impaired تصادفی بُر می‌خورند و کل پایپ‌لاین فاز ۱ و فاز ۲ دوباره اجرا می‌شود؛ سپس آماره مشاهده‌شده با توزیع جایگشتی مقایسه می‌شود."],
             fill=C50, border=C100, accent=C500, body_size=10.8)
    add_panel(slide, M, 4.12, CW, 1.05, [
        {"text": "نتیجه: تفاوت دو گروه از نظر آماری معنادار نیست (p > 0.05)؛ این مدل یک چارچوب تحلیلی است.", "size": 14.5, "bold": True, "color": WHITE, "align": PP_ALIGN.CENTER, "space_after": 3},
        {"text": "میانگین تفاوت جایگشتی: −3.92 با انحراف معیار 10.05", "size": 10.5, "color": C300, "align": PP_ALIGN.CENTER, "space_after": 0},
    ], fill=C800, border=C700, accent=GOLD, pl=0.22, pr=0.22)
    warns = [
        ("حجم نمونه Impaired", "۹۳ سوژه در برابر ۱۶۸ گره باعث نویز بیشتر در برآورد همبستگی می‌شود"),
        ("تعداد کم یال‌های منفی", "فقط ۲ یال از ۱۱۲۲ یال منفی است و اثر رقابت ناچیز است"),
        ("ماهیت همبستگی", "همبستگی بین‌فردی ساختاری است و نشان‌دهنده اتصال عملکردی مستقیم نیست"),
        ("دامنه نتیجه‌گیری", "نتیجه آزمون جایگشت نشان می‌دهد تفاوت‌ها برای ادعای بالینی کافی نیستند"),
    ]
    gap4 = 0.15
    w4 = (CW - 3 * gap4) / 4
    for i, (title, body) in enumerate(warns):
        add_card(slide, M + i * (w4 + gap4), 5.42, w4, 1.35, title=title, body=body,
                 fill=C50, border=C100, accent=C500, title_color=C700, title_size=12.0, body_size=9.7)
    add_notes(slide, "روش آزمون جایگشت، نتایج p=0.58 و p=0.68 و تبیین دامنه تحلیل بدون ادعای بالینی.")


def slide22(slide):
    add_header(slide, "۰۵ · کد و تحویل", "کد، اجرا و بازتولیدپذیری", 22)
    add_code_block(slide, M, 1.50, 6.75, 4.90, [
        "pip install -r requirements.txt",
        "",
        "$ python code/phase1.py --data-dir data",
        "  # a few seconds -> graph, neighbors, stats",
        "",
        "$ python code/phase2.py",
        "  # ~2.5 min (150 permutations)",
        "",
        "$ python scripts/build_submission.py",
        "  # GTP_Ebadollah_40323115132.zip",
    ], title="Terminal", size=11.0)
    add_card(slide, 7.55, 1.50, 5.23, 1.90, title="phase1.py · ساخت گراف",
             body=["parse_stats_table + load_features", "design + residualize + pairwise_corr", "bh_fdr + build_edges → graph, PNG, neighbors"],
             fill=C50, border=C100, accent=C500, title_color=C700, title_size=13.5, body_size=10.5)
    add_card(slide, 7.55, 3.55, 5.23, 1.90, title="phase2.py · بازی",
             body=["class StagHunt: payoffs, is_nash,", "greatest_ne, best_response", "pair table + limbic4 + sweep + permutation"],
             fill=C50, border=C100, accent=C500, title_color=C700, title_size=13.5, body_size=10.5)
    add_card(slide, 7.55, 5.60, 5.23, 0.80, title=None,
             body=["راستی‌آزمایی: خطای پتانسیل 3.997e-14 · تأیید همه تعادل‌ها · اجرای مستقل phase2 بدون feature_table"],
             fill=GOLD_BG, border=GOLD_LINE, accent=GOLD, body_size=9.8)
    add_notes(slide, "دستور اجرای فاز ۱ و ۲ و ساخت ZIP، معرفی توابع و اعتبارسنجی.")


def slide23(slide):
    add_header(slide, "۰۵ · کد و تحویل", "مدل‌های مقایسه: دو دید متفاوت روی همان گراف", 23)
    gap = 0.20
    w = (CW - gap) / 2
    # left card: baseline 3-level
    x1 = M
    add_shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, x1, 1.50, w, 4.90, fill=C50, line=C100, line_w=1.0, radius=0.07)
    add_shape(slide, MSO_SHAPE.RECTANGLE, x1 + w - 0.085, 1.62, 0.06, 4.66, fill=C500)
    add_text(slide, x1 + 0.14, 1.64, w - 0.36, 0.32, "مدل پایه سه‌سطحی (baseline_levels.py)", size=13.5, color=C700, bold=True, space_after=0)
    slide.shapes.add_picture(str(OUT / "baseline_resilience_curve.png"), Inches(x1 + 1.12), Inches(2.02), width=Inches(3.75))
    add_text(slide, x1 + 0.14, 4.72, w - 0.36, 1.48, [
        "• استراتژی: Low / Mid / High برای هر ۱۶۸ ناحیه",
        "• مطلوبیت: هماهنگی با همسایه + سود − هزینه وابسته به آتروفی",
        "• بازی پتانسیل؛ خروجی‌ها با پیشوند baseline_*",
    ], size=10.3, color=INK, space_after=3)
    # right card: threshold contagion
    x2 = M + w + gap
    add_shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, x2, 1.50, w, 4.90, fill=C50, line=C100, line_w=1.0, radius=0.07)
    add_shape(slide, MSO_SHAPE.RECTANGLE, x2 + w - 0.085, 1.62, 0.06, 4.66, fill=C500)
    add_text(slide, x2 + 0.14, 1.64, w - 0.36, 0.32, "مدل سرایت آستانه‌ای (مقایسه)", size=13.5, color=C700, bold=True, space_after=0)
    slide.shapes.add_picture(str(OUT / "baseline_contagion_curve.png"), Inches(x2 + 1.12), Inches(2.02), width=Inches(3.75))
    add_text(slide, x2 + 0.14, 4.72, w - 0.36, 1.48, [
        "• هر ناحیه سالم یا آسیب‌دیده؛ بذر بیماری دو هیپوکامپ",
        "• قانون: سهم وزنی همسایه‌های آسیب‌دیده ≥ آستانه θ",
        "• نقطه چرخش حدود θ = 0.20؛ در θ = 0.20: Control ۲۲ و Impaired ۶ ناحیه",
    ], size=10.3, color=INK, space_after=3)
    add_text(slide, M, 6.52, CW, 0.35,
             "هر دو مدل مکمل‌اند و جای بازی اصلی (شکار گوزن) را نمی‌گیرند؛ نتیجه‌شان هم به پارامتر حساس است.",
             size=10.2, color=MUTED, align=PP_ALIGN.CENTER, space_after=0)
    add_notes(slide, "معرفی دو مدل مقایسه‌ای: مدل پایه سه‌سطحی و مدل سرایت آستانه‌ای.")


def slide24(slide):
    add_header(slide, "۰۵ · کد و تحویل", "مدل‌ها و مثال‌های تکمیلی", 24)
    gap = 0.20
    w = (CW - 2 * gap) / 3
    cards = [
        ("مثال سه‌نفره با داده واقعی", [
            "بازیکنان: هیپوکامپ چپ و راست + پوتامن چپ",
            "۲۷ پروفایل با اعداد واقعی گروه Control",
            "سه تعادل: LLL، MMM، HHH",
            "MMM هم بیشینه پتانسیل و هم پرداخت‌غالب",
            "HHH تله هماهنگی؛ بدون شبکه فقط MMM",
            "کد: code/toy_example.py",
        ]),
        ("پنج بازی جایگزین (examples5.py)", [
            "A · رقابت روی یال منفی (r = −0.28)",
            "B · سرایت آستانه‌ای با بذر هیپوکامپ",
            "C · تلاش پیوسته شبکه (Bonacich)",
            "D · مجموع‌صفر بیماری × دفاع مغز",
            "E · همکارانه: مقدار شاپلی ۶ ناحیه",
        ]),
        ("شش مثال سخت‌افزاری", [
            "H1 · UART: هماهنگی نرخ baud (۴ تعادل)",
            "H2 · CAN: بدون تعادل خالص (تورم اولویت)",
            "H3 · I2C: دوراهی اجتماعی clock stretching",
            "H4 · باس مشترک: تعادل مختلط p ≈ 0.553",
            "H5 · انتخاب پروتکل روی گراف (۱۶ تعادل)",
            "H6 · SPI: انتخاب فرکانس با عدم قطعیت",
            "کد: code/hardware_examples.py",
        ]),
    ]
    for i, (title, body) in enumerate(cards):
        add_card(slide, M + i * (w + gap), 1.50, w, 4.90, title=title, body=body,
                 fill=C50, border=C100, accent=C500, title_color=C700, title_size=13.0, body_size=10.1)
    add_text(slide, M, 6.55, CW, 0.35,
             "این مثال‌ها جایگزین فاز ۱ و ۲ اصلی نیستند؛ جزئیات در docs/EXAMPLES.md و docs/HARDWARE_EXAMPLES.md",
             size=10.2, color=MUTED, align=PP_ALIGN.CENTER, space_after=0)
    add_notes(slide, "معرفی مختصر مثال سه‌نفره، پنج بازی جایگزین و شش مثال سخت‌افزاری.")


def slide25(slide):
    add_header(slide, "۰۵ · جمع‌بندی", "محدودیت‌های مدل و داده", 25)
    cards = [
        ("۱ · همبستگی ساختاری", "همبستگی بین افراد است؛ به معنی اتصال عملکردی مستقیم مغز نیست."),
        ("۲ · حجم نمونه Impaired", "۹۳ سوژه در برابر ۱۶۸ گره نویز همبستگی را افزایش داد و آستانه به ۰.۳۲۷ رسید."),
        ("۳ · فقط ۲ یال منفی", "از ۱۱۲۲ یال؛ جنبه رقابت در داده واقعی بسیار کم‌رنگ است."),
        ("۴ · پارامترهای مدل", "η = 0.4، φ = 0.5، چگالی ۸٪ و h انتخاب مدل‌سازی‌اند؛ جاروب η گزارش شد."),
        ("۵ · آزمون جایگشت", "با p = 0.58 و p = 0.68 تفاوت دو گروه از نویز تصادفی برچسب‌ها بیشتر نیست."),
        ("۶ · شباهت خانوادگی", "از خانواده بازی‌های آستانه‌ای؛ نوآوری: انتخاب تعادل، ریسک‌غالب، g_i وابسته به آتروفی، p* و جایگشت."),
    ]
    gap = 0.20
    w = (CW - 2 * gap) / 3
    for i, (title, body) in enumerate(cards):
        row, col = divmod(i, 3)
        add_card(slide, M + col * (w + gap), 1.50 + row * 2.28, w, 2.10, title=title, body=body,
                 fill=C50, border=C100, accent=C500 if i != 4 else GOLD, title_color=C700, title_size=13.2, body_size=10.5)
    add_shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, M, 6.12, CW, 0.65, fill=C800, radius=0.12)
    add_text(slide, M + 0.2, 6.22, CW - 0.4, 0.45, "این پیاده‌سازی یک چارچوب تحلیلی بر پایه نظریه بازی‌هاست و ادعای تشخیص بالینی ندارد.",
             size=12.5, color=WHITE, bold=True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, space_after=0)
    add_notes(slide, "مرور شش محدودیت اصلی داده و مدل و تأکید بر ماهیت تحلیلی نتایج.")


def slide26(slide):
    set_dark_bg(slide)
    add_text(slide, M, 0.35, CW - 0.25, 0.28, "۰۵ · جمع‌بندی و تحویل", size=10.5, color=C300, bold=True, space_after=0)
    add_text(slide, M, 0.60, CW - 0.30, 0.65, "تحویل نهایی و جمع‌بندی", size=25, color=WHITE, bold=True, space_after=0, line_spacing=1.0)
    add_shape(slide, MSO_SHAPE.RECTANGLE, 12.69, 0.42, 0.07, 0.80, fill=GOLD)
    add_shape(slide, MSO_SHAPE.RECTANGLE, M, 1.26, CW, 0.014, fill=C800)
    add_code_block(slide, M, 1.55, 6.10, 3.85, [
        "GTP_Ebadollah_40323115132/",
        "├── code/",
        "│   ├── common.py",
        "│   ├── phase1.py",
        "│   └── phase2.py",
        "├── outputs/",
        "│   ├── graph.png",
        "│   ├── graph_neighbors.txt",
        "│   ├── payoff_matrix.csv",
        "│   ├── game_output.json",
        "│   └── ... supporting outputs",
        "└── video.mp4",
    ], title="GTP_Ebadollah_40323115132.zip", size=10.2, fill=C800, border=C700)
    summaries = [
        "فاز ۱: ۱۶۸ گره، ۱۱۲۲ یال، residual + FDR + دو گراف",
        "فاز ۲: شکار گوزن، ۴ مؤلفه، جدول پرداخت، تعادل نش",
        "آزمون جایگشت: p = 0.58 و 0.68 (تفاوت آماری معنادار نیست)",
        "بازتولیدپذیری: کد پایتون + build_submission.py + خروجی‌ها",
    ]
    for i, txt in enumerate(summaries):
        y = 1.55 + i * 0.95
        add_card(slide, 6.85, y, 5.93, 0.82, title=None, body=[txt],
                 fill=C800, border=C700, accent=C500, body_color=C50, body_size=10.8)
    add_text(slide, M, 5.62, CW, 0.40, f"{STUDENT} — {STUDENT_ID}", size=16, color=WHITE, bold=True, space_after=0)
    add_text(slide, M, 6.05, CW, 0.30, f"مخزن: {REPO}  ·  درس نظریه بازی‌ها و تحلیل گراف", size=10.5, color=C300, space_after=0)
    add_text(slide, M, 6.45, CW, 0.42, "ممنون از توجه شما", size=14, color=C300, bold=True, align=PP_ALIGN.CENTER, space_after=0)
    add_footer_dark(slide, 26)
    add_notes(slide, "جمع‌بندی، ساختار ZIP تحویلی، نام دانشجو و تشکر پایانی.")


SLIDES = [
    slide01, slide02, slide03, slide04, slide05, slide06, slide07, slide08, slide09, slide10,
    slide11, slide12, slide13, slide14, slide15, slide16, slide17, slide18, slide19, slide20,
    slide21, slide22, slide23, slide24, slide25, slide26,
]


REQUIRED_INPUTS = [
    OUT / "graph.png",
    OUT / "graph_neighbors.txt",
    OUT / "payoff_matrix.csv",
    OUT / "game_output.json",
    OUT / "stag_hunt_summary.png",
    OUT / "node_atrophy.csv",
    OUT / "baseline_resilience_curve.png",
    OUT / "baseline_contagion_curve.png",
]


def check_inputs():
    missing = [str(p) for p in REQUIRED_INPUTS if not p.is_file()]
    if missing:
        raise SystemExit("Missing required input files:\n  " + "\n  ".join(missing))


def main():
    ap = argparse.ArgumentParser(description="Build the GTP project presentation.")
    ap.add_argument("--out", default=str(DEST), help="output pptx path")
    ap.add_argument("--check-only", action="store_true", help="only check inputs, do not build")
    args = ap.parse_args()

    check_inputs()
    if args.check_only:
        print("All inputs present.")
        return

    prs = Presentation()
    prs.slide_width = Inches(SW)
    prs.slide_height = Inches(SH)
    blank = prs.slide_layouts[6]

    for fn in SLIDES:
        slide = prs.slides.add_slide(blank)
        fn(slide)

    out = Path(args.out).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(out))
    print(f"Saved: {out}")
    print(f"Slides: {len(prs.slides)}")
    print(f"Size: {out.stat().st_size:,} bytes")


if __name__ == "__main__":
    main()
