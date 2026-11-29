"""
Fast line wrapping for shaped (Hindi) text.

fpdf2's multi_cell re-shapes the whole current line with HarfBuzz after every character it adds, so its cost grows
with the square of the paragraph length. With the Phase 4 paragraphs (120-150 words each) a Hindi report took
110-130 s, over the 120 s server timeout. Here each word is measured once (cached per font and size), lines are
filled greedily, and each finished line is drawn with one cell(), which shapes only that line. Spaces separate
Devanagari clusters, so summing word widths matches the shaped line closely; a 2% margin absorbs the difference.

Text is left-aligned (no justification); used only where the report language is Hindi. Lines are drawn in the
Devanagari font itself (it also has Latin digits and letters): with the Latin "serif" font first and Devanagari as a
fallback, a cell() that begins with digits drew them with the other font's glyph ids.
"""
from fpdf.enums import XPos, YPos

SAFETY = 0.98


def _width(pdf, word, cache):
    key = (pdf.font_family, pdf.font_style, pdf.font_size_pt, word)
    w = cache.get(key)
    if w is None:
        w = cache[key] = pdf.get_string_width(word)
    return w


def wrap(pdf, text, width):
    cache = pdf.__dict__.setdefault("_fastwrap_cache", {})
    space = _width(pdf, " ", cache)
    lines = []
    for chunk in str(text).split("\n"):
        words = chunk.split(" ")
        line, w = [], 0.0
        for word in words:
            ww = _width(pdf, word, cache)
            add = ww if not line else space + ww
            if line and w + add > width * SAFETY:
                lines.append(" ".join(line))
                line, w = [word], ww
            else:
                line.append(word)
                w += add
        lines.append(" ".join(line))
    return lines


def para(pdf, text, size=10, style="", color=(0, 0, 0), ink=(0, 0, 0)):
    pdf.font(size, style, family="deva")
    pdf.set_text_color(*color)
    h = size * 0.56
    for line in wrap(pdf, text, pdf.body_w):
        if pdf.get_y() + h > pdf.h - pdf.b_margin:
            pdf.add_page()
        pdf.set_x(pdf.l_margin)
        pdf.cell(pdf.body_w, h, line, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.ln(1.5)
    pdf.set_text_color(*ink)


def bullets(pdf, items, size=10, color=(0, 0, 0), indent=4):
    pdf.font(size, family="deva")
    h = size * 0.53
    width = pdf.body_w - indent - 1
    for item in items:
        lines = wrap(pdf, item, width)
        pdf.need(len(lines) * h + 1)
        y = pdf.get_y()
        pdf.set_fill_color(*color)
        pdf.circle(pdf.l_margin + indent - 2, y + size * 0.28, 0.8, style="F")
        for line in lines:
            if pdf.get_y() + h > pdf.h - pdf.b_margin:
                pdf.add_page()
            pdf.set_x(pdf.l_margin + indent + 1)
            pdf.cell(width, h, line, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        pdf.ln(0.8)
    pdf.ln(1)
