# core/utils/abhi.py
"""
"अभी" (right now) and the day's plain-language verdict, for /aaj-ka-panchang/ and /mera-panchang/.

    windows(city, place)   every timed span of the day for one place: choghadiya, hora, Rahu/Gulika/Yamaganda,
                           the four muhurats, special yogas and cautions (Panchak, Vyatipata, Bhadra...) and the
                           running tithi, nakshatra, yoga and karana. Each is
                           {"k": good|avoid|neutral|info, "g": group, "n": [en, hi], "w": [en, hi], "s": ts, "e": ts}.
                           The page script shows the ones running now, labelled "अभी", and the next change.
    verdict(city)          three or four short lines, [(icon, en, hi)], telling what today is good for and what to
                           keep for another time, in words rather than colours.

Times are Unix seconds so the browser can compare them with its own clock; the page is built once in the morning.
Owner's tone rule: reassure, never frighten.
"""
from django.utils import translation
from django.utils.translation import gettext

from . import day_periods

GROUPS = {   # group -> (English, Hindi) label shown above its items
    "kaal": ("Time to avoid", "टालने का समय"),
    "muhurat": ("Muhurat", "मुहूर्त"),
    "chog": ("Choghadiya", "चौघड़िया"),
    "hora": ("Hora", "होरा"),
    "yoga": ("Special yoga", "विशेष योग"),
    "caution": ("Caution", "सावधानी"),
    "limb": ("Panchang", "पंचांग"),
}

KAAL = {   # key in city_day -> (English, Hindi, why en, why hi)
    "rahu_kaal": ("Rahu Kaal", "राहुकाल", "Do not start anything new; ongoing work carries on.",
                  "नया काम शुरू न करें; चल रहा काम चलता रहे।"),
    "gulika_kaal": ("Gulika Kaal", "गुलिक काल", "Avoid new beginnings; whatever starts now tends to repeat.",
                    "नई शुरुआत टालें; इस समय शुरू काम दोहराना पड़ता है।"),
    "yamaganda": ("Yamaganda", "यमगण्ड", "Avoid new beginnings and travel.", "नई शुरुआत और यात्रा टालें।"),
}
MUHURAT = [   # index in city_day["muhurats"] -> (why en, why hi)
    ("Best for puja, meditation and study.", "पूजा, ध्यान और पढ़ाई के लिए सबसे अच्छा।"),
    ("Good for any important work (not on Wednesdays).", "हर ज़रूरी काम के लिए शुभ (बुधवार को नहीं)।"),
    ("Good for work where you want to win: exams, interviews, court.",
     "जीत वाले कामों के लिए शुभ: परीक्षा, साक्षात्कार, मुक़दमा।"),
    ("Evening puja, especially of Shiva.", "सन्ध्या पूजा, विशेषकर शिव पूजा।"),
]
# Shown, but they only restrict particular things (Panchak: wood, roofing, southward travel; Ganda Mool: births),
# so they do not turn the whole "अभी" card red.
SOFT_CAUTIONS = {"Panchak", "Ganda Mool nakshatra"}
LIMBS = [("tithi", "Tithi", "तिथि", "paksha_tithi"), ("nakshatra", "Nakshatra", "नक्षत्र", "nakshatra"),
         ("yoga", "Yoga", "योग", "yoga"), ("karana", "Karana", "करण", "karana")]


def _hi(text):
    """A panchang word or a catalogued phrase in Hindi."""
    from ..templatetags.vp import t
    with translation.override("hi"):
        out = gettext(text)
        if out == text:
            out = t(text)
    return out


def _ts(dt):
    return int(dt.timestamp()) if dt else None


def windows(city, place):
    """All timed spans of the day for one place (see module docstring)."""
    rows = []

    def add(kind, group, name, why, start, end):
        s, e = _ts(start), _ts(end)
        if s and e and e > s:
            rows.append({"k": kind, "g": group, "n": list(name), "w": list(why), "s": s, "e": e})

    for key, (en, hi, why_en, why_hi) in KAAL.items():
        a, b = city.get(key) or (None, None)
        add("avoid", "kaal", (en, hi), (why_en, why_hi), a, b)
    wednesday = city.get("vaar") == "Budhwar"
    for i, (name, a, b) in enumerate(city.get("muhurats") or []):
        if i == 1 and wednesday:
            continue
        add("good", "muhurat", name, MUHURAT[i], a, b)
    d = city.get("date")
    if d is None and city.get("sunrise"):
        d = city["sunrise"].date()
    if d is not None:
        from datetime import timedelta
        # the previous night too: before sunrise (early morning, or a city abroad read from India) it is still running
        nights = [(day_periods.cached(place, d - timedelta(days=1)), ("night",)), (day_periods.cached(place, d), ("day", "night"))]
        for per, parts in nights:
            for part in parts:
                for c in per["choghadiya"][part]:
                    add(c["kind"], "chog", (c["name"], c["name_hi"]), c["good"], c["start"], c["end"])
                for h in per["hora"][part]:
                    add("neutral", "hora", (f"{h['planet']} hora", f"{h['planet_hi']} होरा"), h["good"], h["start"], h["end"])
    for y in city.get("special_yogas") or []:
        add("good", "yoga", (y["name"], _hi(y["name"])), (y["meaning"], _hi(y["meaning"])), y["start"], y["end"])
    for x in city.get("cautions") or []:
        notes = " ".join(x.get("notes") or [])
        add("neutral" if x["key"] in SOFT_CAUTIONS else "avoid", "caution", (x["key"], _hi(x["key"])), (notes, " ".join(_hi(n) for n in x.get("notes") or [])),
            x["start"], x["end"])
    for key, en, hi, field in LIMBS:
        value, end = city.get(field), city.get(f"{key}_end")
        if value and end:
            add("info", "limb", (f"{en}: {value}", f"{hi}: {_hi(value)}"), ("", ""), city.get("sunrise"), end)
    rows.sort(key=lambda r: r["s"])
    return rows


def verdict(city):
    """[(icon, English, Hindi)] - the day in three or four plain lines."""
    out = []
    yogas = city.get("special_yogas") or []
    cautions = [c for c in city.get("cautions") or [] if c["key"] != "Panchak"]
    good = city.get("good_for") or []
    if yogas:
        y = yogas[0]
        out.append(("🌟", f"Good day for important work: {y['name']} from {y['start']:%H:%M}.",
                    f"ज़रूरी काम के लिए अच्छा दिन: {_hi(y['name'])} {y['start']:%H:%M} से।"))
    elif good:
        names = [g["title"] for g in good[:3]]
        out.append(("✅", "Good today for: " + ", ".join(names) + ".",
                    "आज इनके लिए शुभ: " + ", ".join(_hi(n) for n in names) + "।"))
    for c in cautions[:1]:
        out.append(("⚠️", f"Until {c['end']:%H:%M}: {c['key']}; keep new auspicious work for after that.",
                    f"{c['end']:%H:%M} तक {_hi(c['key'])}; नए शुभ काम उसके बाद करें।"))
    guide, shop = city.get("guide") or {}, city.get("shopping") or {}
    if guide.get("buy") and shop.get("home"):
        hi_items = ", ".join(_hi(shop["home"]).split(", ")[:5])
        out.append(("🛍️", f"Shopping: {guide['buy']}.", f"खरीदारी: {hi_items}।"))
    shool = (city.get("disha_shool") or {})
    if shool.get("directions"):
        remedy = shool.get("remedy") or ("", "")
        out.append(("🧭", f"Avoid travelling {shool['directions']} (Disha Shool); if you must go, the remedy is: {remedy[0].lower()}.",
                    f"{_hi(shool['directions'])} दिशा की यात्रा टालें (दिशा शूल); जाना ही हो तो {remedy[1]}।"))
    a, b = city.get("rahu_kaal") or (None, None)
    if a and b:
        out.append(("⏰", f"Rahu Kaal {a:%H:%M}–{b:%H:%M}: do not start anything new.",
                    f"राहुकाल {a:%H:%M}–{b:%H:%M}: नया काम शुरू न करें।"))
    return out


def status_card(city, d, festivals_today=()):
    """Text for the shareable 'aaj ka panchang' image (drawn in the browser, static/js/status-card.js)."""
    from .festival_names_hi import hindi_name
    from ..templatetags.vp import EXTRA_HI
    weekdays_hi = ["सोमवार", "मंगलवार", "बुधवार", "गुरुवार", "शुक्रवार", "शनिवार", "रविवार"]
    hm = lambda x: x.strftime("%H:%M") if x else "–"
    name = city["name"]
    m = city.get("muhurats") or []
    abhijit = (m[1][1], m[1][2]) if len(m) > 1 else (None, None)
    rows = lambda hi: [
        ("तिथि" if hi else "Tithi", (_hi(city["paksha_tithi"]) if hi else city["paksha_tithi"]) + (f" ({hm(city['tithi_end'])} तक)" if hi else f" (till {hm(city['tithi_end'])})")),
        ("नक्षत्र" if hi else "Nakshatra", (_hi(city["nakshatra"]) if hi else city["nakshatra"]) + (f" ({hm(city['nakshatra_end'])} तक)" if hi else f" (till {hm(city['nakshatra_end'])})")),
        ("योग" if hi else "Yoga", _hi(city["yoga"]) if hi else city["yoga"]),
        ("सूर्योदय / सूर्यास्त" if hi else "Sunrise / Sunset", f"{hm(city['sunrise'])} / {hm(city['sunset'])}"),
        ("राहुकाल" if hi else "Rahu Kaal", f"{hm(city['rahu_kaal'][0])} – {hm(city['rahu_kaal'][1])}"),
        ("अभिजीत मुहूर्त" if hi else "Abhijit Muhurat", f"{hm(abhijit[0])} – {hm(abhijit[1])}"),
        ("दिशा शूल" if hi else "Disha Shool", _hi(city["disha_shool"]["directions"]) if hi else city["disha_shool"]["directions"]),
    ]
    fest = [f["name"] for f in festivals_today][:2]
    tips = [v for v in verdict(city) if v[0] in ("🌟", "✅", "⚠️")][:2]
    return {
        "hi": {"title": "आज का पंचांग", "date": f"{weekdays_hi[d.weekday()]}, {d.day} {EXTRA_HI[d.strftime('%B')]} {d.year}",
               "city": name[1] if isinstance(name, (list, tuple)) else name, "rows": rows(True),
               "fest": "🙏 " + ", ".join(hindi_name(x) for x in fest) if fest else "",
               "samvat": f"विक्रम संवत् {city['era']['vikram']}" if city.get("era") else "",
               "tips_h": "आज की सलाह", "tips": [f"{i} {h}" for i, _, h in tips]},
        "en": {"title": "Aaj Ka Panchang", "date": f"{d:%A, %d %B %Y}",
               "city": name[0] if isinstance(name, (list, tuple)) else name, "rows": rows(False),
               "fest": "🙏 " + ", ".join(fest) if fest else "",
               "samvat": f"Vikram Samvat {city['era']['vikram']}" if city.get("era") else "",
               "tips_h": "Today's advice", "tips": [f"{i} {e}" for i, e, _ in tips]},
    }
