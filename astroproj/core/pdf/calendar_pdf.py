# core/pdf/calendar_pdf.py
"""
The free Hindu calendar as a PDF people can print, or keep on the phone and write in like a wall calendar.

    render(year, month, hindi, site_url)  -> one month on one A4 landscape page (/hindu-calendar/<year>/<month>/pdf/)
    render_year(year, hindi, site_url)    -> the whole year: a cover with how to use it, twelve months, and a page
                                             for birthdays, anniversaries and other dates to remember
                                             (/hindu-calendar/<year>/pdf/)

Every date has a notes space, and every month a notes line, as fillable PDF form fields: tap, type, save, and the
notes stay in the visitor's own copy of the file (nothing is sent to us). Printed, the same spaces are ruled lines
for a pen.

Same data as the web page (core/utils/hindu_calendar.py). Devanagari is shaped with HarfBuzz (fpdf2 text shaping),
the same fonts as the paid books (core/pdf/book.py). The form fields are added afterwards with pypdf (add_fields).
"""
import calendar
import io
from pathlib import Path

from django.utils import translation
from fpdf import FPDF

from ..utils import hindu_calendar as hc

VERSION = 2            # bump to rebuild cached PDFs after a layout change (2: notes fields)
FONT_DIR = Path(__file__).resolve().parent.parent / "data" / "fonts"

INK = (43, 33, 28)
MAROON = (110, 31, 26)
BROWN = (139, 69, 19)
SAFFRON = (204, 102, 26)
GREY = (110, 100, 92)
LINE = (226, 210, 186)
SHUKLA = (255, 253, 247)
KRISHNA = (244, 237, 226)
GREEN = (46, 107, 58)
RED = (192, 57, 43)


class CalendarPDF(FPDF):
    def __init__(self, hindi):
        super().__init__(orientation="L", unit="mm", format="A4")
        self.hindi = hindi
        self.set_auto_page_break(False)
        self.set_margins(10, 10, 10)
        self.add_font("sans", "", str(FONT_DIR / "NotoSans-Regular.ttf"))
        self.add_font("sans", "B", str(FONT_DIR / "NotoSans-Bold.ttf"))
        self.add_font("deva", "", str(FONT_DIR / "NotoSerifDevanagari-Regular.ttf"))
        self.add_font("deva", "B", str(FONT_DIR / "NotoSerifDevanagari-Bold.ttf"))
        self.set_fallback_fonts(["sans"] if hindi else ["deva"])
        self.set_text_shaping(True)

    def font(self, size, style=""):
        self.set_font("deva" if self.hindi else "sans", style, size)

    def fit(self, text, width):
        """Shorten text with an ellipsis until it fits the width."""
        if self.get_string_width(text) <= width:
            return text
        while text and self.get_string_width(text + "…") > width:
            text = text[:-1]
        return text.rstrip(" /,") + "…"

    def text_at(self, x, y, w, text, size, style="", color=INK, align="L"):
        self.font(size, style)
        self.set_text_color(*color)
        self.set_xy(x, y)
        self.cell(w, size * 0.42, self.fit(text, w), align=align)


def _moon(pdf, x, y, kind):
    """Purnima: open circle; Amavasya: filled circle; Ekadashi: small saffron dot."""
    if kind == "purnima":
        pdf.set_draw_color(*BROWN); pdf.set_fill_color(255, 248, 220); pdf.set_line_width(0.35)
        pdf.ellipse(x - 2.2, y, 4.4, 4.4, style="DF")
    elif kind == "amavasya":
        pdf.set_fill_color(*INK)
        pdf.ellipse(x - 2.2, y, 4.4, 4.4, style="F")
    elif kind == "ekadashi":
        pdf.set_fill_color(*SAFFRON)
        pdf.ellipse(x - 1.5, y + 0.7, 3, 3, style="F")


MM = 72 / 25.4          # points per millimetre


def _ruled(pdf, x, y, w, h, gap=4.2):
    """Faint writing lines in a notes space (for a pen when printed)."""
    pdf.set_draw_color(*LINE)
    pdf.set_line_width(0.15)
    yy = y + gap
    while yy <= y + h - 0.6:
        pdf.dashed_line(x, yy, x + w, yy, 0.8, 0.8)
        yy += gap


def draw_month(pdf, year, month, hindi, site_url, fields):
    """One month on a new page. Appends notes fields to `fields`: (page, name, x, y, w, h, font size) in mm."""
    from ..templatetags.vp import fest, t
    cal = hc.month(year, month)
    i = 1 if hindi else 0
    pdf.add_page()
    page = pdf.page - 1
    W = pdf.w - 20
    label = f"{hc.MONTHS_HI[month - 1]} {year}" if hindi else f"{calendar.month_name[month]} {year}"
    title = f"हिन्दू कैलेंडर {label}" if hindi else f"Hindu Calendar {label}"
    masas = []
    for purn, _ in cal["masas"]:
        if purn and t(purn) not in masas:
            masas.append(t(purn))

    # header
    pdf.text_at(10, 9, W * 0.62, title, 20, "B", MAROON)
    sep = "  |  "                 # plain ASCII: "·" and "→" are missing from the Devanagari font
    sub = ((("हिन्दू मास (पूर्णिमान्त): " if hindi else "Hindu month (purnimanta): ") + " - ".join(masas) + sep)
           if masas else "")
    sub += ("तिथि और नक्षत्र वाराणसी के सूर्योदय पर" + sep + "त्योहार काशी के नियमों से" if hindi
            else "Tithi and nakshatra at Varanasi sunrise" + sep + "festivals by Kashi rules")
    pdf.text_at(10, 19, W, sub, 9, "", GREY)
    from django.conf import settings
    brand = getattr(settings, "SITE_NAME_HI" if hindi else "SITE_NAME", "")
    pdf.text_at(10 + W * 0.62, 10, W * 0.38, brand, 12, "B", BROWN, align="R")

    # weekday header
    top = 26
    cw = W / 7
    pdf.set_fill_color(*BROWN)
    pdf.rect(10, top, W, 7, style="F")
    for k, wd in enumerate(hc.WEEKDAYS_LONG):
        pdf.text_at(10 + k * cw, top + 1.6, cw, wd[i], 9.5, "B", (255, 255, 255), align="C")
    top += 7

    rows = len(cal["weeks"])
    bottom = pdf.h - 25
    ch = (bottom - top) / rows
    notes_min = 9.5 if rows == 6 else 11.5          # at least this much of every cell stays free for notes
    for r, week in enumerate(cal["weeks"]):
        for k, x in enumerate(week):
            cx, cy = 10 + k * cw, top + r * ch
            pdf.set_draw_color(*LINE)
            pdf.set_line_width(0.3)
            if not x:
                pdf.set_fill_color(250, 247, 242)
                pdf.rect(cx, cy, cw, ch, style="DF")
                continue
            pdf.set_fill_color(*(KRISHNA if x["paksha"] == "Krishna" else SHUKLA))
            pdf.rect(cx, cy, cw, ch, style="DF")
            pdf.text_at(cx + 1.8, cy + 1.2, 12, str(x["day"]), 13, "B", RED if k == 0 else MAROON)
            kind = "purnima" if x["purnima"] else "amavasya" if x["amavasya"] else "ekadashi" if x["ekadashi"] else ""
            if kind:
                _moon(pdf, cx + cw - 4, cy + 1.6, kind)
            inner = cw - 3.6
            tithi = f"{t(x['paksha'])} {t(x['tithi'])}" if x["tithi"] not in ("Purnima", "Amavasya") else t(x["tithi"])
            # tithi beside the date number, nakshatra under it
            pdf.text_at(cx + 10, cy + 2.2, inner - 13, tithi, 7.4, "B", BROWN)
            y = cy + 7.6
            pdf.text_at(cx + 1.8, y, inner, t(x["nakshatra"]), 6.6, "", GREY)
            y += 3.3
            notes_top = cy + ch - notes_min
            room = int((notes_top - y) // 3.3)
            shown = x["festivals"][:max(room, 0)]
            for n, f in enumerate(shown):
                extra = len(x["festivals"]) - len(shown)
                text = fest(f["name"])
                if n == len(shown) - 1 and extra > 0:
                    text = pdf.fit(text, inner - 7) + f" +{extra}"
                pdf.text_at(cx + 1.8, y, inner, text, 6.8, "B" if f["high"] else "", MAROON if f["high"] else GREEN)
                y += 3.3
            ny = max(y + 0.4, notes_top)
            _ruled(pdf, cx + 1.2, ny, cw - 2.4, cy + ch - ny - 0.4, gap=3.6)
            fields.append((page, f"{year}-{month:02d}-{x['day']:02d}", cx + 0.8, ny, cw - 1.6, cy + ch - ny - 0.5, 7))

    # footer: legend and periods, then the month's own notes line, then the link
    y = bottom + 1.6
    x = 12
    for kind, name in (("purnima", "पूर्णिमा" if hindi else "Purnima"), ("amavasya", "अमावस्या" if hindi else "Amavasya"),
                       ("ekadashi", "एकादशी" if hindi else "Ekadashi")):     # the cells' marks, drawn, not glyphs
        _moon(pdf, x + 2.2, y + 0.4, kind)
        pdf.font(8)
        w = pdf.get_string_width(name) + 2
        pdf.text_at(x + 5, y + 0.6, w, name, 8, "", GREY)
        x += w + 9
    for fill, name in ((SHUKLA, "शुक्ल पक्ष" if hindi else "Shukla paksha"),
                       (KRISHNA, "कृष्ण पक्ष" if hindi else "Krishna paksha")):
        pdf.set_fill_color(*fill)
        pdf.set_draw_color(*LINE)
        pdf.rect(x, y + 0.6, 4.4, 4, style="DF")
        pdf.font(8)
        w = pdf.get_string_width(name) + 2
        pdf.text_at(x + 6, y + 0.6, w, name, 8, "", GREY)
        x += w + 10
    if cal["periods"]:
        per = ("अवधि: " if hindi else "Periods: ") + "; ".join(
            f"{fest(p['name'])} {p['start'].day}/{p['start'].month} - {p['end'].day}/{p['end'].month}" for p in cal["periods"])
        pdf.text_at(10 + W * 0.5, y, W * 0.5, per, 8, "", GREY, align="R")
    y += 6
    lab = "इस महीने के नोट्स:" if hindi else "Notes for the month:"
    pdf.font(8.5, "B")
    lw = pdf.get_string_width(lab) + 3
    pdf.text_at(10, y + 0.8, lw, lab, 8.5, "B", MAROON)
    pdf.set_draw_color(*LINE)
    pdf.set_line_width(0.3)
    pdf.rect(10 + lw, y, W - lw, 8.2)
    fields.append((page, f"{year}-{month:02d}-notes", 10 + lw + 0.4, y + 0.3, W - lw - 0.8, 7.6, 8))
    url = f"{site_url}/{'hi/' if hindi else ''}hindu-calendar/{year}/{hc.MONTH_SLUGS[month - 1]}/"
    foot = (f"किसी भी तारीख के खाने में टैप करके लिखें और फ़ाइल सेव करें  |  हर दिन का पूरा पंचांग: {url}" if hindi else
            f"Tap any date to write in it, then save the file  |  every day's full panchang: {url}")
    pdf.text_at(10, y + 9.6, W, foot, 7.5, "", BROWN)
    return title, brand


def _cover(pdf, year, hindi, site_url):
    from django.conf import settings
    brand = getattr(settings, "SITE_NAME_HI" if hindi else "SITE_NAME", "")
    pdf.add_page()
    W = pdf.w - 20
    pdf.set_fill_color(*MAROON)
    pdf.rect(0, 0, pdf.w, 62, style="F")
    pdf.text_at(10, 16, W, (f"हिन्दू कैलेंडर {year}" if hindi else f"Hindu Calendar {year}"), 32, "B", (255, 255, 255), "C")
    pdf.text_at(10, 34, W, ("तिथि, नक्षत्र, व्रत और त्योहार, काशी के नियमों से" if hindi
                            else "Tithi, nakshatra, vrat and festivals, by Kashi rules"), 13, "", (255, 236, 200), "C")
    pdf.text_at(10, 46, W, brand, 13, "B", (255, 255, 255), "C")
    steps = ([("1", "किसी भी तारीख के खाने के नीचे वाली खाली जगह पर टैप करें।"),
              ("2", "जो लिखना हो लिखें: जन्मदिन, बिल, डॉक्टर, व्रत का संकल्प, कुछ भी।"),
              ("3", "फ़ाइल सेव करें। आपके नोट्स आपकी इसी फ़ाइल में रहते हैं, कहीं भेजे नहीं जाते।"),
              ("4", "छापना हो तो प्रिंट करें: वही जगह पेन से लिखने की लाइनें बन जाती है।")]
             if hindi else
             [("1", "Tap the empty space at the bottom of any date."),
              ("2", "Write what you need: birthdays, bills, doctor, a vrat sankalp, anything."),
              ("3", "Save the file. Your notes stay inside your copy of it; nothing is sent anywhere."),
              ("4", "Prefer paper? Print it: the same spaces become ruled lines for a pen.")])
    y = 74
    left = 128                                   # width of the left column (mm)
    pdf.text_at(14, y, left, "कैसे इस्तेमाल करें" if hindi else "How to use it", 15, "B", MAROON)
    y += 10
    for n, text in steps:
        pdf.set_fill_color(*SAFFRON)
        pdf.ellipse(14, y + 0.4, 6.5, 6.5, style="F")
        pdf.text_at(14, y + 1.4, 6.5, n, 10, "B", (255, 255, 255), "C")
        pdf.font(11)
        pdf.set_text_color(*INK)
        pdf.set_xy(24, y)
        pdf.multi_cell(left - 12, 5.4, text)
        y = pdf.get_y() + 4
    y += 2
    tip = ("फ़ोन पर: Adobe Acrobat Reader, Xodo, Samsung Notes या iPhone की Files ऐप में खोलें। "
           "कंप्यूटर पर: Adobe Reader या Chrome/Edge ब्राउज़र।"
           if hindi else
           "On a phone: open it in Adobe Acrobat Reader, Xodo, Samsung Notes or the iPhone Files app. "
           "On a computer: Adobe Reader, or the Chrome or Edge browser.")
    pdf.font(9.5)
    pdf.set_text_color(*GREY)
    pdf.set_xy(14, y)
    pdf.multi_cell(left, 5, tip)
    _year_festivals(pdf, year, hindi, 74, 14 + left + 10, pdf.w - (14 + left + 10) - 12)
    url = f"{site_url}/{'hi/' if hindi else ''}hindu-calendar/"
    pdf.text_at(10, pdf.h - 18, W, ("हर दिन का पूरा पंचांग, मुहूर्त और राहुकाल: " if hindi else
                                    "Every day's full panchang, muhurat and Rahu Kaal: ") + url, 10, "", BROWN, "C")
    return brand


def _year_festivals(pdf, year, hindi, top, x0, width):
    """The year's major festivals (not the monthly vrats) in two columns on the cover, Kashi dates."""
    from ..templatetags.vp import fest
    from ..utils import festival_calculations as fc
    monthly = {"Ekadashi", "Purnima", "Amavasya", "Vrat", "Period", "Sankranti"}
    rows = [f for f in fc.compute_festivals(year) if f["importance"] == "high"
            and (f["category"] not in monthly or f["slug"] == "makar-sankranti")]
    seen, picked = set(), []
    for f in sorted(rows, key=lambda f: f["date"]):
        if f["slug"] not in seen and f["date"].year == year:
            seen.add(f["slug"])
            picked.append(f)
    pdf.text_at(x0, top, width, (f"{year} के प्रमुख त्योहार (काशी)" if hindi else f"Major festivals {year} (Kashi)"),
                15, "B", MAROON)
    top += 10
    cols = 2
    bottom = pdf.h - 24
    line = 4.5
    per = int((bottom - top) // line)
    picked = picked[:per * cols]
    cw = width / cols
    for n, f in enumerate(picked):
        c, r = n // per, n % per
        x, y = x0 + c * cw, top + r * line
        d = f["date"]
        when = f"{d.day} {hc.MONTHS_HI[d.month - 1]}" if hindi else d.strftime("%d %b")
        pdf.text_at(x, y, 17, when, 8.2, "B", BROWN)
        pdf.text_at(x + 17, y, cw - 19, fest(f["name"]), 8.2, "", INK)


def _important_dates(pdf, year, hindi, fields):
    """Last page: a box per month for birthdays, anniversaries, death anniversaries (tithi) and the like."""
    pdf.add_page()
    page = pdf.page - 1
    W = pdf.w - 20
    pdf.text_at(10, 9, W, (f"ज़रूरी तारीखें {year}: जन्मदिन, सालगिरह, बरसी" if hindi
                           else f"Dates to remember {year}: birthdays, anniversaries, barsi"), 18, "B", MAROON)
    pdf.text_at(10, 18.5, W, ("तिथि से मनाए जाने वाले जन्मदिन और श्राद्ध की तारीख हर साल बदलती है; "
                              "varanasipanchang.com पर तिथि-जन्मदिन और श्राद्ध तिथि कैलकुलेटर से निकालें।" if hindi else
                              "Birthdays kept by tithi and shradh dates move every year; find them with the tithi birthday "
                              "and shradh tithi calculators on varanasipanchang.com."), 8.5, "", GREY)
    cols, rws = 4, 3
    bw, bh = W / cols, (pdf.h - 36) / rws
    for m in range(12):
        c, r = m % cols, m // cols
        x, y = 10 + c * bw, 26 + r * bh
        pdf.set_draw_color(*LINE)
        pdf.set_line_width(0.3)
        pdf.set_fill_color(*SHUKLA)
        pdf.rect(x + 1, y + 1, bw - 2, bh - 2, style="DF")
        name = hc.MONTHS_HI[m] if hindi else calendar.month_name[m + 1]
        pdf.text_at(x + 3, y + 2.6, bw - 6, name, 11, "B", BROWN)
        _ruled(pdf, x + 3, y + 8, bw - 6, bh - 10, gap=5)
        fields.append((page, f"{year}-{m + 1:02d}-dates", x + 2, y + 8, bw - 4, bh - 10, 9))


def add_fields(data, fields):
    """Make the notes spaces typeable: multiline text fields with an invisible border (pypdf)."""
    from pypdf import PdfReader, PdfWriter
    from pypdf.generic import (ArrayObject, BooleanObject, DictionaryObject, FloatObject, NameObject,
                               NumberObject, TextStringObject)
    reader = PdfReader(io.BytesIO(data))
    writer = PdfWriter()
    writer.append(reader)
    helv = DictionaryObject({NameObject("/Type"): NameObject("/Font"), NameObject("/Subtype"): NameObject("/Type1"),
                             NameObject("/BaseFont"): NameObject("/Helvetica"),
                             NameObject("/Encoding"): NameObject("/WinAnsiEncoding")})
    refs = ArrayObject()
    for page_no, name, x, y, w, h, size in fields:
        page = writer.pages[page_no]
        ph = float(page.mediabox.height)
        rect = ArrayObject([FloatObject(round(x * MM, 2)), FloatObject(round(ph - (y + h) * MM, 2)),
                            FloatObject(round((x + w) * MM, 2)), FloatObject(round(ph - y * MM, 2))])
        annot = DictionaryObject({
            NameObject("/Type"): NameObject("/Annot"), NameObject("/Subtype"): NameObject("/Widget"),
            NameObject("/FT"): NameObject("/Tx"), NameObject("/T"): TextStringObject(name),
            NameObject("/TU"): TextStringObject(name), NameObject("/Rect"): rect, NameObject("/F"): NumberObject(4),
            NameObject("/Ff"): NumberObject(4096),                                   # multiline
            NameObject("/DA"): TextStringObject(f"/Helv {size} Tf 0.17 0.13 0.11 rg"),
            NameObject("/MK"): DictionaryObject(), NameObject("/P"): page.indirect_reference,
        })
        ref = writer._add_object(annot)
        if "/Annots" not in page:
            page[NameObject("/Annots")] = ArrayObject()
        page["/Annots"].append(ref)
        refs.append(ref)
    writer._root_object[NameObject("/AcroForm")] = writer._add_object(DictionaryObject({
        NameObject("/Fields"): refs, NameObject("/NeedAppearances"): BooleanObject(True),
        NameObject("/DA"): TextStringObject("/Helv 8 Tf 0 g"),
        NameObject("/DR"): DictionaryObject({NameObject("/Font"): DictionaryObject({NameObject("/Helv"): helv})}),
    }))
    out = io.BytesIO()
    writer.write(out)
    return out.getvalue()


def render(year, month, hindi, site_url=""):
    with translation.override("hi" if hindi else "en"):
        pdf = CalendarPDF(hindi)
        fields = []
        title, brand = draw_month(pdf, year, month, hindi, site_url, fields)
        pdf.set_title(title)
        pdf.set_creator(brand)
        return add_fields(bytes(pdf.output()), fields)


def render_year(year, hindi, site_url=""):
    with translation.override("hi" if hindi else "en"):
        pdf = CalendarPDF(hindi)
        fields = []
        brand = _cover(pdf, year, hindi, site_url)
        for m in range(1, 13):
            draw_month(pdf, year, m, hindi, site_url, fields)
        _important_dates(pdf, year, hindi, fields)
        pdf.set_title(f"हिन्दू कैलेंडर {year}" if hindi else f"Hindu Calendar {year}")
        pdf.set_creator(brand)
        return add_fields(bytes(pdf.output()), fields)
