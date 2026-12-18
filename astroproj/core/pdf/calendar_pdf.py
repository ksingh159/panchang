# core/pdf/calendar_pdf.py
"""
The free Hindu calendar as a PDF for one city: a panchang calendar people keep on the phone and write in like a wall
calendar, or print.

    render(year, month, hindi, site_url, place, system)   one month: the grid page and its details page
    render_year(year, hindi, site_url, place, system)     cover, twelve months (two pages each), dates-to-remember page

place  = a cities.CITIES dict (default Varanasi); sunrise, sunset, tithi, nakshatra and every time are for it.
system = "purnimanta" (North India) or "amanta" (South and West India) month names.

Grid page, every date: real Moon phase picture, tithi and nakshatra at local sunrise with their end times,
sunrise and sunset, Moon sign change, festivals (Kashi rules), regional festivals and melas, government holidays
and national days; a green bar when an auspicious yoga covers the whole day, a purple bar in Panchak, and a notes
space. Details page: everything again with exact times (Sankranti, Moon sign changes, Panchak, grahan and its
sutak, auspicious yogas), and a big notes box for the month.

Notes spaces are fillable PDF form fields (add_fields): tap, type, save; notes stay in the visitor's own copy.
Data: core/utils/calendar_data.py. Moon pictures: core/data/moon/moon-01..30.png (one per tithi, drawn by
tools, no photos).
"""
import calendar
import io
import logging
from datetime import timedelta
from pathlib import Path

from django.utils import translation
from fpdf import FPDF

from ..utils import calendar_data as cd
from ..utils import cities
from ..utils import hindu_calendar as hc

logging.getLogger("fontTools").setLevel(logging.WARNING)     # subsetting chatter, every render

VERSION = 4            # bump to rebuild cached PDFs after a layout change (3: city panchang, details pages)
DATA = Path(__file__).resolve().parent.parent / "data"
FONT_DIR = DATA / "fonts"
MOON_DIR = DATA / "moon"

INK = (43, 33, 28)
MAROON = (110, 31, 26)
BROWN = (139, 69, 19)
SAFFRON = (204, 102, 26)
GREY = (110, 100, 92)
LINE = (226, 210, 186)
SHUKLA = (255, 253, 247)
KRISHNA = (244, 237, 226)
GREEN = (34, 120, 52)
GREEN_BG = (226, 242, 222)
RED = (192, 57, 43)
PURPLE = (118, 68, 160)
TEAL = (22, 104, 118)
WHITE = (255, 255, 255)

MASA_HI = {"Chaitra": "चैत्र", "Vaishakha": "वैशाख", "Jyeshtha": "ज्येष्ठ", "Ashadha": "आषाढ़", "Shravana": "श्रावण",
           "Bhadrapada": "भाद्रपद", "Ashwina": "आश्विन", "Kartika": "कार्तिक", "Margashirsha": "मार्गशीर्ष",
           "Pausha": "पौष", "Magha": "माघ", "Phalguna": "फाल्गुन"}
WD_SHORT = [("Sun", "रवि"), ("Mon", "सोम"), ("Tue", "मंगल"), ("Wed", "बुध"), ("Thu", "गुरु"), ("Fri", "शुक्र"), ("Sat", "शनि")]
SYSTEM = {"purnimanta": ("purnimanta", "पूर्णिमान्त"), "amanta": ("amanta", "अमान्त")}
MM = 72 / 25.4          # points per millimetre
BRAND = "Varanasi Panchang"         # the brand name stays in English, in Hindi files too (owner's rule)
BRAND_DIR = Path(__file__).resolve().parent.parent.parent / "static" / "brand"
HEADER_LOGO = BRAND_DIR / "pdf-page-header-logo.png"          # 479 x 160
COVER_LOGO = BRAND_DIR / "pdf-cover-logo-1800w.png"
WATERMARK_SRC = BRAND_DIR / "icon-elephant-1024-transparent.png"


def _watermark_image():
    """The elephant mark, faded to a whisper, for the middle of every page (made once per process)."""
    global _WATERMARK
    if _WATERMARK is None:
        from PIL import Image
        im = Image.open(WATERMARK_SRC).convert("RGBA")
        im.thumbnail((400, 400))
        r, g, b, a = im.split()
        im.putalpha(a.point(lambda v: int(v * 0.07)))
        _WATERMARK = im
    return _WATERMARK


_WATERMARK = None
_COVER = None


def _cover_logo():
    """The cover logo at print size (the 1800 px original would add 0.8 MB to every file)."""
    global _COVER
    if _COVER is None:
        from PIL import Image
        im = Image.open(COVER_LOGO).convert("RGBA")
        im.thumbnail((900, 900))
        _COVER = im
    return _COVER


def _watermark(pdf, cx, cy, size=95):
    pdf.image(_watermark_image(), x=cx - size / 2, y=cy - size / 2, w=size, h=size)


def _pill(pdf, x, y, text, color, size=5.6):
    """A small rounded label with white text; returns its width."""
    w = pdf.width(text, size, "B") + 2.2
    pdf.set_fill_color(*color)
    pdf.rect(x, y - 0.1, w, 2.9, style="F", round_corners=True, corner_radius=0.9)
    pdf.text_at(x, y + 0.1, w, text, size, "B", WHITE, "C")
    return w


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
        return text.rstrip(" /,(") + "…"

    def text_at(self, x, y, w, text, size, style="", color=INK, align="L"):
        self.font(size, style)
        self.set_text_color(*color)
        self.set_xy(x, y)
        self.cell(w, size * 0.42, self.fit(text, w), align=align)

    def width(self, text, size, style=""):
        self.font(size, style)
        return self.get_string_width(text)


class Words:
    """The few words the PDF needs, in one language."""

    def __init__(self, hindi):
        from ..templatetags.vp import fest, t
        self.hindi, self.i = hindi, (1 if hindi else 0)
        self._t, self._fest = t, fest

    def pick(self, en, hi):
        return hi if self.hindi else en

    def p(self, pair):
        return pair[self.i] if pair else ""

    def t(self, s):
        return self._t(s)

    def fest(self, s):
        return self._fest(s)

    def masa(self, s, adhik=False):
        name = MASA_HI.get(s, s) if self.hindi else s
        return (self.pick("Adhik ", "अधिक ") + name) if adhik else name

    def month(self, m):
        return hc.MONTHS_HI[m - 1] if self.hindi else calendar.month_name[m]

    def mon(self, m):
        return hc.MONTHS_HI[m - 1] if self.hindi else calendar.month_abbr[m]

    def wd(self, k):
        return WD_SHORT[k][self.i]

    def city(self, place):
        name = place.get("name")
        if isinstance(name, (list, tuple)):
            return name[self.i]
        return name or ""


def _size(pdf, text, width, size, smallest, style=""):
    """The largest font size (down to `smallest`) at which `text` fits `width`."""
    while size > smallest and pdf.width(text, size, style) > width:
        size -= 0.2
    return size


def _same(a, b):
    """Whether a holiday and a festival name are the same day's same event (Holi / Holi (Rangwali), Ram/Rama Navami)."""
    def words(s):
        return {x.strip("()/,").lower().rstrip("a") for x in s.split() if len(x.strip("()/,")) > 3}
    return bool(words(a) & words(b))


def _hm(dt):
    return dt.strftime("%H:%M") if dt else ""


def _moon(pdf, x, y, n, size=6.2):
    """The Moon as it looks on this tithi (1-30)."""
    if 1 <= n <= 30:
        pdf.image(str(MOON_DIR / f"moon-{n:02d}.png"), x=x, y=y, w=size, h=size)


def _sun_icon(pdf, x, y, r=0.9):
    pdf.set_fill_color(*SAFFRON)
    pdf.ellipse(x, y, 2 * r, 2 * r, style="F")


def _ruled(pdf, x, y, w, h, gap=4.2):
    """Faint writing lines in a notes space (for a pen when printed)."""
    pdf.set_draw_color(*LINE)
    pdf.set_line_width(0.15)
    yy = y + gap
    while yy <= y + h - 0.6:
        pdf.dashed_line(x, yy, x + w, yy, 0.8, 0.8)
        yy += gap


def _fname(f, x, w, system):
    """A festival's name; in amanta months an Amavasya takes the amanta month's name (Kartika -> Ashwina Amavasya)."""
    name = f["name"]
    if system == "amanta" and f["category"] == "Amavasya" and x["masa"] and x["amanta"] and x["masa"] != x["amanta"]:
        name = name.replace(x["masa"], x["amanta"])
    return w.fest(name)


def _day_events(x, w, system, prev):
    """What one cell lists, most important first: [(text, colour, bold)]."""
    out = []
    if x.get("kshaya"):                 # a tithi no sunrise sees: say so, or it looks missing
        k = x["kshaya"]
        out.append((w.pick(f"{w.t(k['name'])} kshaya {_hm(k['start'])}-{_hm(k['end'])}",
                           f"{w.t(k['name'])} क्षय {_hm(k['start'])}-{_hm(k['end'])}"), BROWN, True))
    others = [f["name"] for f in x["festivals"]] + [r["name"][0] for r in x["regional"]]
    for h in x["holidays"]:
        if not any(_same(h["name"][0], o) for o in others):      # the red date already says "holiday"
            out.append((w.p(h["name"]), RED, True))
    for g in x["grahan"]:
        v = g["view"]
        name = g["hindi"] if w.hindi else g["name"].split(" ", 1)[-1]
        if not v.get("visible"):
            out.append((name + w.pick(" (not seen here)", " (यहाँ नहीं दिखेगा)"), INK, False))
        elif v.get("sutak_applies"):
            out.append((name + w.pick(f", sutak from {_hm(v['sutak_start'])}", f", सूतक {_hm(v['sutak_start'])} से"),
                        INK, True))
        else:
            out.append((name + w.pick(" (no sutak)", " (सूतक नहीं)"), INK, True))
    hol = [h["name"][0] for h in x["holidays"]]
    for f in x["festivals"]:
        if f["high"]:
            out.append((_fname(f, x, w, system), RED if any(_same(h, f["name"]) for h in hol) else MAROON, True))
    key, adhik = ("masa", "adhik_p") if system == "purnimanta" else ("amanta", "adhik_a")
    if prev is not None and x[key] and x[key] != prev[key]:
        out.append((w.masa(x[key], x[adhik]) + w.pick(" month begins", " मास आरम्भ"), BROWN, True))
    for c in x["moon_change"]:
        out.append((w.pick(f"Moon enters {c['sign']} {_hm(c['at'])}", f"चन्द्र {w.t(c['sign'])} में {_hm(c['at'])}"),
                    PURPLE if c["sign"] in ("Kumbh", "Meen") else GREY, False))
    for r in x["regional"]:
        if r["kind"] != "snan":
            out.append((w.p(r["name"]), TEAL, r["kind"] == "mela"))
    for f in x["festivals"]:
        if not f["high"]:
            out.append((_fname(f, x, w, system), BROWN, False))
    for r in x["regional"]:
        if r["kind"] == "snan":
            out.append((w.p(r["name"]), TEAL, False))
    for r in x["days"]:
        out.append((w.p(r["name"]), GREY, False))
    return out


def _tithi_text(x, w, short=False):
    name = w.t(x["tithi"])
    end = x["tithi_end"]
    if not end or end.date() > x["date"] + timedelta(days=1):
        return name
    if end >= x["sunrise"] + timedelta(days=1) - timedelta(minutes=1):
        return name
    return name + (f" {_hm(end)}" if short else w.pick(f" till {_hm(end)}", f" {_hm(end)} तक"))


# Coloured dots for the special yogas: (colour, filled). Hollow = "results multiply", not plainly auspicious.
YOGA_DOTS = {
    "sarvartha-siddhi": ((34, 120, 52), True), "amrit-siddhi": ((30, 110, 200), True),
    "guru-pushya": ((214, 160, 20), True), "ravi-pushya": ((232, 108, 20), True),
    "ravi-yoga": ((200, 50, 90), True), "dwipushkar": ((120, 90, 60), False), "tripushkar": ((43, 33, 28), False),
}
# Tithis a visitor can ask to have highlighted on every occurrence: key -> (en, hi, test on a festival row)
MARKS = {
    "ekadashi": ("Ekadashi", "एकादशी", lambda f: f["category"] == "Ekadashi"),
    "sankashti": ("Sankashti Chaturthi", "संकष्टी चतुर्थी", lambda f: f["slug"] == "sankashti-chaturthi"),
    "vinayaka": ("Vinayaka Chaturthi", "विनायक चतुर्थी", lambda f: f["slug"] == "vinayaka-chaturthi"),
    "pradosh": ("Pradosh", "प्रदोष", lambda f: f["slug"] in ("pradosh-vrat",) or "Pradosh" in f["name"]),
    "shivaratri": ("Masik Shivaratri", "मासिक शिवरात्रि", lambda f: f["slug"] in ("masik-shivaratri", "maha-shivaratri")),
    "durgashtami": ("Masik Durgashtami", "मासिक दुर्गाष्टमी", lambda f: f["slug"] in ("masik-durgashtami", "durga-ashtami")),
    "purnima": ("Purnima", "पूर्णिमा", lambda f: f["category"] == "Purnima"),
    "amavasya": ("Amavasya", "अमावस्या", lambda f: f["category"] == "Amavasya"),
}
MARK_COLOR = (230, 120, 20)
MARK_BG = (255, 240, 205)
MAX_MARKS = 3


def clean_marks(values):
    """Up to three known mark keys, in a fixed order."""
    picked = [k for k in MARKS if k in set(values or [])]
    return tuple(picked[:MAX_MARKS])


def _marked(x, marks):
    """The mark keys this day carries."""
    return [k for k in marks if any(MARKS[k][2](f) for f in x["festivals"])]


def _nak_no(name):
    from ..utils.constants import NAKSHATRA_NAMES
    return NAKSHATRA_NAMES.index(name) + 1 if name in NAKSHATRA_NAMES else 0


def _dot(pdf, x, y, color, filled, r=0.95):
    pdf.set_draw_color(*color)
    pdf.set_line_width(0.35)
    if filled:
        pdf.set_fill_color(*color)
        pdf.ellipse(x, y, 2 * r, 2 * r, style="DF")
    else:
        pdf.ellipse(x, y, 2 * r, 2 * r, style="D")


def draw_grid(pdf, data, w, system, site_url, fields, marks=()):
    """The month grid page. Appends notes fields: (page, name, x, y, w, h, font size) in mm."""
    from ..utils.constants import NAKSHATRA_NAMES
    year, month = data["year"], data["month"]
    place = data["place"]
    pdf.add_page()
    page = pdf.page - 1
    W = pdf.w - 20
    city = w.city(place)

    # header, one line: month and year, then the Hindu months and ritu; city and era on the right
    from django.conf import settings
    from ..utils import samvat
    brand = BRAND
    title = f"{w.month(month)} {year}"
    pdf.text_at(10, 7.5, 70, title, 21, "B", MAROON)
    x0 = 10 + pdf.width(title, 21, "B") + 5
    key, adhik = ("masa", "adhik_p") if system == "purnimanta" else ("amanta", "adhik_a")
    masas = []
    for x in data["days"]:
        name = w.masa(x[key], x[adhik])
        if x[key] and name not in masas:
            masas.append(name)
    masa_text = " - ".join(masas)
    pdf.text_at(x0, 8.6, 150, masa_text, 12.5, "B", BROWN)
    x1 = x0 + pdf.width(masa_text, 12.5, "B") + 2
    pdf.text_at(x1, 10.0, 40, f"({w.p(SYSTEM[system])})", 8, "", GREY)
    x1 += pdf.width(f"({w.p(SYSTEM[system])})", 8) + 5
    ritu = ", ".join(w.p(cd.RITU.get(r, (r, r))) for r in data["ritus"])
    pdf.set_fill_color(*SAFFRON)
    ritu_text = w.pick(f"{ritu} ritu", f"{ritu} ऋतु")
    rw = pdf.width(ritu_text, 9.5, "B") + 5
    pdf.rect(x1, 8.4, rw, 5.6, style="F", round_corners=True, corner_radius=1.4)
    pdf.text_at(x1, 9.4, rw, ritu_text, 9.5, "B", WHITE, "C")
    eras = samvat.era_years(data["days"][-1]["date"])
    pdf.image(str(HEADER_LOGO), x=10 + W - 33, y=5.6, w=33, h=11)
    pdf.text_at(10 + W * 0.5, 7.4, W * 0.5 - 35, city, 13, "B", MAROON, align="R")
    pdf.text_at(10 + W * 0.4, 13.4, W * 0.6 - 35,
                w.pick(f"Vikram Samvat {eras['vikram']}  |  Shaka {eras['shaka']}",
                       f"विक्रम संवत {eras['vikram']}  |  शक {eras['shaka']}"), 7.8, "", GREY, align="R")

    # weekday header
    top = 18.6
    cw = W / 7
    pdf.set_fill_color(*BROWN)
    pdf.rect(10, top, W, 5.4, style="F")
    for k, wd in enumerate(hc.WEEKDAYS_LONG):
        pdf.text_at(10 + k * cw, top + 1.0, cw, wd[w.i], 8.6, "B", WHITE, align="C")
    top += 5.4

    rows = len(data["weeks"])
    bottom = pdf.h - 19.5
    ch = (bottom - top) / rows
    max_events = 3 if rows == 5 else 2
    line = 2.9
    prev = None
    for r, week in enumerate(data["weeks"]):
        for k, x in enumerate(week):
            cx, cy = 10 + k * cw, top + r * ch
            pdf.set_draw_color(*LINE)
            pdf.set_line_width(0.3)
            if not x:
                pdf.set_fill_color(250, 247, 242)
                pdf.rect(cx, cy, cw, ch, style="DF")
                continue
            mk = _marked(x, marks)
            pdf.set_fill_color(*(MARK_BG if mk else KRISHNA if x["paksha"] == "Krishna" else SHUKLA))
            pdf.rect(cx, cy, cw, ch, style="DF")
            if mk:
                pdf.set_draw_color(*MARK_COLOR)
                pdf.set_line_width(0.7)
                pdf.rect(cx + 0.35, cy + 0.35, cw - 0.7, ch - 0.7)
            red = k == 0 or bool(x["holidays"])
            pdf.text_at(cx + 2, cy + 1.0, 10, str(x["day"]), 13.5, "B", RED if red else MAROON)
            _moon(pdf, cx + cw - 7.6, cy + 0.9, x["tithi_n"])
            tx = cx + (11 if x["day"] >= 10 else 8.4)
            inner = cx + cw - 9.2 - tx
            tt = _tithi_text(x, w, short=True)
            pdf.text_at(tx, cy + 1.3, inner, tt, _size(pdf, tt, inner, 7, 5.9, "B"), "B", MAROON if mk else BROWN)
            # nakshatra by number (key at the foot of the page), then a dot for each yoga that day
            n = _nak_no(x["nakshatra"])
            nk = w.pick("N", "न") + f"{n}"
            if x["nakshatra_end"] and x["nakshatra_end"] < x["sunrise"] + timedelta(days=1):
                nk += f" {_hm(x['nakshatra_end'])}"
            pdf.text_at(tx, cy + 4.6, inner, nk, 6.3, "", GREY)
            dx = tx + pdf.width(nk, 6.3) + 1.6
            seen = []
            for y in x["yogas"]:
                if y["key"] in YOGA_DOTS and y["key"] not in seen and dx < cx + cw - 9:
                    seen.append(y["key"])
                    color, filled = YOGA_DOTS[y["key"]]
                    _dot(pdf, dx, cy + 4.95, color, filled, 0.85)
                    dx += 2.4
            # sunrise-sunset, moonrise, then labels for an all-day shubh yoga and Panchak
            y = cy + 8.1
            _sun_icon(pdf, cx + 2.2, y + 0.45)
            sun = f"{_hm(x['sunrise'])}-{_hm(x['sunset'])}"
            pdf.text_at(cx + 4.4, y, 18, sun, 6.1, "", INK)
            mx = cx + 4.4 + pdf.width(sun, 6.1) + 1.8
            _moon(pdf, mx, y + 0.05, 15, 2.2)
            mr = _hm(x["moonrise"]) if x["moonrise"] else "--:--"
            pdf.text_at(mx + 2.6, y, 10, mr, 6.1, "", INK)
            px = cx + cw - 2
            for flag, text, color in ((x["panchak"], w.pick("Panchak", "पंचक"), PURPLE),
                                      (x["shubh"], w.pick("Shubh", "शुभ"), GREEN)):
                if flag:
                    pw = pdf.width(text, 5.6, "B") + 2.2
                    px -= pw
                    _pill(pdf, px, y, text, color)
                    px -= 0.8
            y += 3.0
            events = _day_events(x, w, system, prev)
            if mk:                                   # the visitor's own tithi first, in their colour
                names = [w.p(MARKS[m][:2]) for m in mk]
                events = [(t, MARK_COLOR, True) if any(nm in t for nm in names) else (t, c, b) for t, c, b in events]
                events.sort(key=lambda e: e[1] != MARK_COLOR)
            prev = x
            shown = events[:max_events]
            extra = len(events) - len(shown)
            for i, (text, color, bold) in enumerate(shown):
                width = cw - 4.2
                if i == len(shown) - 1 and extra > 0:
                    text = pdf.fit(text, width - 5) + f" +{extra}"
                pdf.text_at(cx + 2, y, width, text, 6.4, "B" if bold else "", color)
                y += line
            ny = y + 0.3
            _ruled(pdf, cx + 2, ny, cw - 4, cy + ch - ny - 0.4, gap=3.6)
            fields.append((page, f"{year}-{month:02d}-{x['day']:02d}", cx + 1.6, ny, cw - 3.2, cy + ch - ny - 0.5, 7))

    # footer: what the colours and dots mean, the nakshatra numbers, the link
    y = bottom + 1.2
    x0 = 10

    def key_item(draw, text, size=7, color=INK, style=""):
        nonlocal x0
        draw(x0)
        pdf.text_at(x0 + 3, y, 60, text, size, style, color)
        x0 += 3 + pdf.width(text, size, style) + 4

    for text, color, label in ((w.pick("Shubh", "शुभ"), GREEN, w.pick("auspicious yoga all day", "पूरे दिन शुभ योग")),
                               (w.pick("Panchak", "पंचक"), PURPLE, "")):
        x0 += _pill(pdf, x0, y + 0.2, text, color) + 1.2
        if label:
            pdf.text_at(x0, y, 50, label, 7, "", INK)
            x0 += pdf.width(label, 7) + 4
        else:
            x0 += 3
    _sun_icon(pdf, x0, y + 0.6)
    pdf.text_at(x0 + 2.4, y, 40, w.pick("sunrise-sunset", "सूर्योदय-सूर्यास्त"), 7, "", INK)
    x0 += 2.4 + pdf.width(w.pick("sunrise-sunset", "सूर्योदय-सूर्यास्त"), 7) + 3
    _moon(pdf, x0, y + 0.1, 15, 2.4)
    pdf.text_at(x0 + 2.8, y, 40, w.pick("moonrise", "चन्द्रोदय"), 7, "", INK)
    x0 += 2.8 + pdf.width(w.pick("moonrise", "चन्द्रोदय"), 7) + 4
    for ykey, (color, filled) in YOGA_DOTS.items():
        key_item(lambda xx, c=color, f=filled: _dot(pdf, xx, y + 0.5, c, f, 0.9), w.p(cd.YOGA_NAMES[ykey]))
    if marks:
        key_item(lambda xx: (pdf.set_draw_color(*MARK_COLOR), pdf.set_line_width(0.6),
                             pdf.set_fill_color(*MARK_BG), pdf.rect(xx, y - 0.2, 2.4, 3.2, style="DF")),
                 w.pick("your tithis: ", "आपकी तिथियाँ: ") + ", ".join(w.p(MARKS[m][:2]) for m in marks))
    for color, text in ((RED, w.pick("holiday", "अवकाश")), (TEAL, w.pick("regional, mela", "क्षेत्रीय, मेला")),
                        (GREY, w.pick("national day", "विशेष दिवस"))):
        pdf.text_at(x0, y, 40, text, 7, "B", color)
        x0 += pdf.width(text, 7, "B") + 4
    # nakshatra numbers, two lines
    y += 3.7
    label = w.pick("Nakshatra (N): ", "नक्षत्र (न): ")
    pdf.text_at(10, y, 30, label, 6.6, "B", MAROON)
    lx = 10 + pdf.width(label, 6.6, "B") + 1
    xx, yy = lx, y
    for i, name in enumerate(NAKSHATRA_NAMES, 1):
        item = f"{i} {w.t(name)}"
        iw = pdf.width(f"{i} ", 6.6, "B") + pdf.width(w.t(name), 6.6) + 2.6
        if xx + iw > 10 + W:
            xx, yy = lx, yy + 3.2
        pdf.text_at(xx, yy, 8, f"{i}", 6.6, "B", BROWN)
        pdf.text_at(xx + pdf.width(f"{i} ", 6.6, "B"), yy, 40, w.t(name), 6.6, "", INK)
        xx += iw
    y = yy + 3.6
    url = f"{site_url}/{'hi/' if w.hindi else ''}hindu-calendar/{year}/{hc.MONTH_SLUGS[month - 1]}/"
    foot = w.pick("Tap the lines in any date to write  |  Festival dates by Kashi rules  |  All times on the next page",
                  "किसी भी तारीख की लाइनों पर टैप करके लिखें  |  पर्व तिथियाँ काशी के नियम से  |  सारे समय अगले पृष्ठ पर")
    pdf.text_at(10, y, W * 0.62, foot, 6.8, "", BROWN)
    pdf.text_at(10 + W * 0.55, y, W * 0.45, url, 6.8, "", BROWN, "R")
    _watermark(pdf, pdf.w / 2, top + (bottom - top) / 2)
    return brand


class Flow:
    """Writes lines down columns, moving to the next column when one fills."""

    def __init__(self, pdf, x0, top, bottom, cols, width, gap=6):
        self.pdf, self.x0, self.top, self.bottom = pdf, x0, top, bottom
        self.cols, self.colw, self.gap = cols, (width - gap * (cols - 1)) / cols, gap
        self.c, self.y = 0, top

    @property
    def x(self):
        return self.x0 + self.c * (self.colw + self.gap)

    def need(self, h):
        if self.y + h > self.bottom and self.c < self.cols - 1:
            self.c += 1
            self.y = self.top
        return self.y + h <= self.bottom

    def heading(self, text):
        self.need(7 + 3.4 * 2)            # never leave a heading alone at the foot of a column
        if self.y + 7 > self.bottom:
            return
        if self.y > self.top:
            self.y += 1.6
        self.pdf.text_at(self.x, self.y, self.colw, text, 9, "B", MAROON)
        self.pdf.set_draw_color(*LINE)
        self.pdf.set_line_width(0.3)
        self.pdf.line(self.x, self.y + 4.3, self.x + self.colw, self.y + 4.3)
        self.y += 5.4

    def row(self, when, text, color=INK, bold=False, mark=None, when_w=15):
        if not self.need(3.4):
            return
        if mark:
            self.pdf.set_fill_color(*mark)
            self.pdf.rect(self.x, self.y + 0.3, 1.1, 2.7, style="F")
        self.pdf.text_at(self.x + 1.8, self.y, when_w, when, 7.2, "B", BROWN)
        self.pdf.text_at(self.x + 1.8 + when_w, self.y, self.colw - when_w - 1.8, text, 7.2, "B" if bold else "", color)
        self.y += 3.4


def draw_details(pdf, data, w, system, fields):
    """The month's details page: every event with its exact time, and the month's notes box."""
    year, month = data["year"], data["month"]
    pdf.add_page()
    page = pdf.page - 1
    W = pdf.w - 20
    city = w.city(data["place"])
    pdf.text_at(10, 9, W * 0.7, w.pick(f"{w.month(month)} {year}: festivals, yogas and timings  |  {city}",
                                       f"{w.month(month)} {year}: पर्व, योग और समय  |  {city}"), 15, "B", MAROON)
    pdf.image(str(HEADER_LOGO), x=10 + W - 30, y=5.4, w=30, h=10)
    pdf.text_at(10 + W * 0.5, 10.5, W * 0.5 - 33, w.pick(f"times for {city} ({data['place']['tz']})",
                                                         f"समय {city} के अनुसार"), 8.5, "", GREY, "R")
    f = Flow(pdf, 10, 19, pdf.h - 9, 3, W)

    def when(d):
        return f"{d.day:02d} {w.wd((d.weekday() + 1) % 7)}"

    def dt(t):
        return f"{t.day} {w.mon(t.month)} {_hm(t)}"

    rows = []
    by_date = {x["date"]: x for x in data["days"]}
    for x in data["festivals"]:
        rows.append((x["date"], 0 if x["importance"] == "high" else 2, _fname(x, by_date[x["date"]], w, system),
                     MAROON if x["importance"] == "high" else INK, x["importance"] == "high"))
    for r in data["regional"]:
        region = f" ({w.p(r['region'])})" if r["region"] else ""
        end = (w.pick(" till ", " - ") + f"{r['end'].day} {w.mon(r['end'].month)}") if r["end"] else ""
        rows.append((r["date"], 1, w.p(r["name"]) + end + region, TEAL, r["kind"] == "mela"))
    f.heading(w.pick("Festivals, vrat and melas", "पर्व, व्रत, त्योहार और मेले"))
    for d, _, text, color, bold in sorted(rows, key=lambda r: (r[0], r[1])):
        f.row(when(d), text, color, bold)
    for p in data["periods"]:
        f.row("", f"{w.fest(p['name'])}: {p['start'].day} {w.mon(p['start'].month)} - {p['end'].day} {w.mon(p['end'].month)}",
              GREY)

    if data["holidays"]:
        f.heading(w.pick("Central government holidays", "सरकारी अवकाश (केन्द्र)"))
        for h in data["holidays"]:
            f.row(when(h["date"]), w.p(h["name"]), RED, True)
    if data["intl_days"]:
        f.heading(w.pick("National and world days", "राष्ट्रीय और विश्व दिवस"))
        for h in data["intl_days"]:
            f.row(when(h["date"]), w.p(h["name"]), GREY)

    if data["sankranti"]:
        f.heading(w.pick("Sankranti (Sun changes sign)", "संक्रान्ति (सूर्य का राशि परिवर्तन)"))
        for s in data["sankranti"]:
            ritu = w.p(cd.RITU.get(s["ritu"], (s["ritu"], s["ritu"])))
            f.row(dt(s["at"]), w.pick(f"Sun enters {s['sign']}  (Ritu: {ritu})",
                                       f"सूर्य {w.t(s['sign'])} राशि में  (ऋतु: {ritu})"), INK, True, when_w=22)

    f.heading(w.pick("Grahan and sutak", "ग्रहण और सूतक"))
    if not data["grahan"]:
        f.row("", w.pick("No grahan this month.", "इस महीने कोई ग्रहण नहीं।"), GREY)
    for g in data["grahan"]:
        v = g["view"]
        name = g["hindi"] if w.hindi else g["name"]
        f.row(when(g["date"]), name + (f" ({g['subtype']})" if not w.hindi else ""), INK, True)
        if not v.get("visible"):
            f.row("", w.pick(f"Not visible from {city}: no sutak.", f"{city} से नहीं दिखेगा: सूतक नहीं लगेगा।"), GREY)
            continue
        f.row("", w.pick(f"Sparsh {_hm(v['sparsha'])}, Madhya {_hm(v['madhya'])}, Moksh {_hm(v['moksha'])}",
                         f"स्पर्श {_hm(v['sparsha'])}, मध्य {_hm(v['madhya'])}, मोक्ष {_hm(v['moksha'])}"))
        if v.get("sutak_applies"):
            f.row("", w.pick(f"Sutak from {dt(v['sutak_start'])} till moksh",
                             f"सूतक {dt(v['sutak_start'])} से मोक्ष तक"), RED, True)
        else:
            f.row("", w.pick("Penumbral: no sutak, no fast.", "उपच्छाया: सूतक नहीं, व्रत नहीं।"), GREY)

    ks = [x for x in data["days"] if x.get("kshaya")]
    if ks:
        f.heading(w.pick("Kshaya tithi (no sunrise sees it)", "क्षय तिथि (किसी सूर्योदय पर नहीं)"))
        for x in ks:
            k = x["kshaya"]
            f.row(when(x["date"]), w.pick(f"{k['name']}: {dt(k['start'])} to {dt(k['end'])}",
                                          f"{w.t(k['name'])}: {dt(k['start'])} से {dt(k['end'])} तक"), BROWN, True)
    f.heading(w.pick("Panchak (Moon in Kumbh and Meen)", "पंचक (चन्द्रमा कुम्भ और मीन में)"))
    for p in data["panchak"]:
        f.row("", w.pick(f"{dt(p['start'])}  to  {dt(p['end'])}", f"{dt(p['start'])}  से  {dt(p['end'])} तक"),
              PURPLE, True, mark=PURPLE)

    whole_day = {(s["key"], s["start"]) for x in data["days"] for s in x["shubh_yogas"]}
    f.heading(w.pick("Auspicious yogas (green: the whole day)", "शुभ योग (हरा: पूरे दिन)"))
    for y in data["yogas"]:
        full = (y["key"], y["start"]) in whole_day
        span = f"{_hm(y['start'])}" + (f" ({y['start'].day})" if y["start"].date() != y["date"] else "") \
            + f" - {_hm(y['end'])}" + (f" ({y['end'].day})" if y["end"].date() != y["date"] else "")
        f.row(when(y["date"]), f"{w.p(y['name'])}  {span}", GREEN if y["good"] else INK, full,
              mark=GREEN if full else None)

    f.heading(w.pick("Moon changes sign", "चन्द्र राशि परिवर्तन"))
    for c in data["moon_changes"]:
        f.row(dt(c["at"]), w.t(c["sign"]), PURPLE if c["sign"] in ("Kumbh", "Meen") else INK, when_w=22)

    _watermark(pdf, pdf.w / 2, pdf.h / 2 + 5)
    # the month's notes: the rest of the current column and every column after it
    f.heading(w.pick("Notes for the month", "इस महीने के नोट्स"))
    boxes = 0
    while True:
        x, y = f.x, f.y
        h = f.bottom - y
        if h >= 14:
            pdf.set_draw_color(*LINE)
            pdf.set_line_width(0.3)
            pdf.rect(x, y, f.colw, h)
            _ruled(pdf, x + 1.5, y, f.colw - 3, h, gap=5)
            boxes += 1
            name = f"{year}-{month:02d}-notes" + ("" if boxes == 1 else f"-{boxes}")
            fields.append((page, name, x + 0.4, y + 0.4, f.colw - 0.8, h - 0.8, 9))
        if f.c >= f.cols - 1:
            break
        f.c += 1
        f.y = f.top


def _cover(pdf, w, year, system, place, site_url):
    from django.conf import settings
    brand = BRAND
    city = w.city(place)
    pdf.add_page()
    W = pdf.w - 20
    pdf.image(_cover_logo(), x=12, y=6, w=72, h=72 * 1103 / 1800)
    tx, tw = 92, pdf.w - 92 - 12
    pdf.text_at(tx, 12, tw, w.pick(f"Hindu Calendar {year}", f"हिन्दू कैलेंडर {year}"), 30, "B", MAROON, "C")
    pdf.text_at(tx, 28, tw, city, 18, "B", SAFFRON, "C")
    pdf.text_at(tx, 39, tw, w.pick(f"Sunrise, sunset, moonrise, tithi and nakshatra for {city}  |  {w.p(SYSTEM[system])} months",
                                   f"{city} का सूर्योदय, सूर्यास्त, चन्द्रोदय, तिथि और नक्षत्र  |  {w.p(SYSTEM[system])} मास"),
                10.5, "", INK, "C")
    for n, xx in ((8, tx + 20), (15, tx + tw / 2 - 5), (23, tx + tw - 30)):
        _moon(pdf, xx, 46, n, 8)
    pdf.set_fill_color(*MAROON)
    pdf.rect(0, 58, pdf.w, 1.4, style="F")
    left = 128
    y = 66
    pdf.text_at(14, y, left, w.pick("What every date shows", "हर तारीख में क्या है"), 13, "B", MAROON)
    y += 8
    legend = [
        (lambda yy: _moon(pdf, 13.4, yy + 0.2, 10, 4.4),
         w.pick("Moon picture: the Moon's phase that day. Tithi at sunrise with its end time; N8 = nakshatra 8 "
                "(numbers listed at the foot of each page) with its end time.",
                "चन्द्रमा की तस्वीर: उस दिन चन्द्रमा की कला। सूर्योदय की तिथि, समाप्ति समय सहित; न8 = नक्षत्र 8 "
                "(सूची हर पृष्ठ के नीचे), समाप्ति समय सहित।")),
        (lambda yy: (_sun_icon(pdf, 14, yy + 1), _moon(pdf, 16.6, yy + 0.8, 15, 2.4)),
         w.pick(f"Sunrise-sunset and moonrise at {city}.", f"{city} का सूर्योदय-सूर्यास्त और चन्द्रोदय।")),
        (lambda yy: [_dot(pdf, 13.6 + i * 2.2, yy + 1.2, c, f, 0.8) for i, (c, f) in enumerate(list(YOGA_DOTS.values())[:3])],
         w.pick("Coloured dots: the special yogas that day (key at the foot of each page).",
                "रंगीन बिन्दु: उस दिन के विशेष योग (पहचान हर पृष्ठ के नीचे)।")),
        (lambda yy: _pill(pdf, 13, yy + 0.8, w.pick("Shubh", "शुभ"), GREEN),
         w.pick("An auspicious yoga (Sarvartha Siddhi, Amrit Siddhi, Guru/Ravi Pushya) lasts the whole day.",
                "पूरे दिन शुभ योग (सर्वार्थ सिद्धि, अमृत सिद्धि, गुरु/रवि पुष्य)।")),
        (lambda yy: _pill(pdf, 13, yy + 0.8, w.pick("Panchak", "पंचक"), PURPLE),
         w.pick("Panchak on that day.", "उस दिन पंचक।")),
        (None, w.pick("Kshaya: a tithi that begins and ends between two sunrises is written in the box, with its times.",
                      "क्षय तिथि: जो तिथि दो सूर्योदयों के बीच शुरू होकर खत्म हो जाए, वह समय सहित उसी खाने में लिखी है।")),
        (lambda yy: (pdf.set_fill_color(*RED), pdf.rect(14, yy + 0.6, 2.2, 3.6, style="F")),
         w.pick("Red date: Sunday or a central government holiday. Teal: regional festivals and melas.",
                "लाल तारीख: रविवार या सरकारी अवकाश। हरा-नीला: क्षेत्रीय पर्व और मेले।")),
        (lambda yy: (pdf.set_fill_color(*BROWN), pdf.rect(14, yy + 0.6, 2.2, 3.6, style="F")),
         w.pick("After every month: a page with all timings, Sankranti, grahan and sutak, Panchak and yogas.",
                "हर महीने के बाद एक पृष्ठ: सारे समय, संक्रान्ति, ग्रहण और सूतक, पंचक और योग।")),
    ]
    for draw, text in legend:
        if draw:
            draw(y)
        pdf.font(9.2)
        pdf.set_text_color(*INK)
        pdf.set_xy(25, y)
        pdf.multi_cell(left - 11, 4.4, text)
        y = pdf.get_y() + 1.4
    y += 3
    pdf.text_at(14, y, left, w.pick("Write in it", "इसमें लिखें"), 13, "B", MAROON)
    y += 8
    steps = [w.pick("Tap the lines in any date, or the notes box after each month, and type.",
                    "किसी भी तारीख की लाइनों पर, या हर महीने के बाद नोट्स वाले डिब्बे में टैप करके लिखें।"),
             w.pick("Save the file. Notes stay in your copy; nothing is sent anywhere.",
                    "फ़ाइल सेव करें। नोट्स आपकी इसी फ़ाइल में रहते हैं, कहीं भेजे नहीं जाते।"),
             w.pick("Open it in Adobe Acrobat Reader, Xodo, or Chrome/Edge.",
                    "Adobe Acrobat Reader, Xodo या Chrome/Edge में खोलें।"),
             w.pick("Printed, the same lines are for a pen.", "छापने पर यही लाइनें पेन से लिखने के लिए हैं।")]
    for n, text in enumerate(steps, 1):
        pdf.set_fill_color(*SAFFRON)
        pdf.ellipse(14, y + 0.2, 5.6, 5.6, style="F")
        pdf.text_at(14, y + 1.1, 5.6, str(n), 9, "B", WHITE, "C")
        pdf.font(9.6)
        pdf.set_text_color(*INK)
        pdf.set_xy(22, y)
        pdf.multi_cell(left - 8, 4.6, text)
        y = pdf.get_y() + 2.2
    _year_festivals(pdf, w, year, 66, 14 + left + 10, pdf.w - (14 + left + 10) - 12)
    url = f"{site_url}/{'hi/' if w.hindi else ''}hindu-calendar/"
    pdf.text_at(10, pdf.h - 12, W, w.pick("Every day's full panchang, muhurat and Rahu Kaal: ",
                                          "हर दिन का पूरा पंचांग, मुहूर्त और राहुकाल: ") + url, 9.5, "", BROWN, "C")
    return brand


def _year_festivals(pdf, w, year, top, x0, width):
    """The year's major festivals (not the monthly vrats) in two columns on the cover, Kashi dates."""
    from ..utils import festival_calculations as fc
    monthly = {"Ekadashi", "Purnima", "Amavasya", "Vrat", "Period", "Sankranti"}
    rows = [f for f in fc.compute_festivals(year) if f["importance"] == "high"
            and (f["category"] not in monthly or f["slug"] == "makar-sankranti")]
    seen, picked = set(), []
    for f in sorted(rows, key=lambda f: f["date"]):
        if f["slug"] not in seen and f["date"].year == year:
            seen.add(f["slug"])
            picked.append(f)
    pdf.text_at(x0, top, width, w.pick(f"Major festivals {year} (Kashi)", f"{year} के प्रमुख त्योहार (काशी)"),
                13, "B", MAROON)
    top += 8
    cols, line = 2, 4.4
    per = int((pdf.h - 20 - top) // line)
    picked = picked[:per * cols]
    cw = width / cols
    for n, f in enumerate(picked):
        c, r = n // per, n % per
        x, y = x0 + c * cw, top + r * line
        d = f["date"]
        pdf.text_at(x, y, 15, f"{d.day} {w.mon(d.month)}", 8, "B", BROWN)
        pdf.text_at(x + 15, y, cw - 17, w.fest(f["name"]), 8, "", INK)


def _important_dates(pdf, w, year, fields):
    """Last page: a box per month for birthdays, anniversaries, death anniversaries (tithi) and the like."""
    pdf.add_page()
    page = pdf.page - 1
    W = pdf.w - 20
    pdf.text_at(10, 9, W, w.pick(f"Dates to remember {year}: birthdays, anniversaries, barsi",
                                 f"ज़रूरी तारीखें {year}: जन्मदिन, सालगिरह, बरसी"), 18, "B", MAROON)
    pdf.text_at(10, 18.5, W, w.pick("Birthdays kept by tithi and shradh dates move every year; find them with the tithi "
                                    "birthday and shradh tithi calculators on varanasipanchang.com.",
                                    "तिथि से मनाए जाने वाले जन्मदिन और श्राद्ध की तारीख हर साल बदलती है; "
                                    "varanasipanchang.com पर तिथि-जन्मदिन और श्राद्ध तिथि कैलकुलेटर से निकालें।"),
                8.5, "", GREY)
    cols, rws = 4, 3
    bw, bh = W / cols, (pdf.h - 36) / rws
    for m in range(12):
        c, r = m % cols, m // cols
        x, y = 10 + c * bw, 26 + r * bh
        pdf.set_draw_color(*LINE)
        pdf.set_line_width(0.3)
        pdf.set_fill_color(*SHUKLA)
        pdf.rect(x + 1, y + 1, bw - 2, bh - 2, style="DF")
        pdf.text_at(x + 3, y + 2.6, bw - 6, w.month(m + 1), 11, "B", BROWN)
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


def _place(place):
    return place or cities.get("varanasi")


def render(year, month, hindi, site_url="", place=None, system="purnimanta", marks=()):
    place = _place(place)
    with translation.override("hi" if hindi else "en"):
        w = Words(hindi)
        pdf = CalendarPDF(hindi)
        fields = []
        data = cd.month(year, month, place)
        brand = draw_grid(pdf, data, w, system, site_url, fields, clean_marks(marks))
        draw_details(pdf, data, w, system, fields)
        pdf.set_title(f"{w.month(month)} {year} - {w.city(place)}")
        pdf.set_creator(brand)
        return add_fields(bytes(pdf.output()), fields)


def render_year(year, hindi, site_url="", place=None, system="purnimanta", marks=()):
    place = _place(place)
    with translation.override("hi" if hindi else "en"):
        w = Words(hindi)
        pdf = CalendarPDF(hindi)
        fields = []
        brand = _cover(pdf, w, year, system, place, site_url)
        for m in range(1, 13):
            data = cd.month(year, m, place)
            draw_grid(pdf, data, w, system, site_url, fields, clean_marks(marks))
            draw_details(pdf, data, w, system, fields)
        _important_dates(pdf, w, year, fields)
        pdf.set_title(w.pick(f"Hindu Calendar {year} - {w.city(place)}", f"हिन्दू कैलेंडर {year} - {w.city(place)}"))
        pdf.set_creator(brand)
        return add_fields(bytes(pdf.output()), fields)
