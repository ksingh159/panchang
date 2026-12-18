# core/utils/shubh_check.py
"""
"Kya aaj ___ shubh hai?" - a yes/no answer for one everyday activity, today and tomorrow, with the reason in one
line and the next good dates (/kya-aaj-shubh-hai/<activity>/).

Purchases and ceremonies use the muhurat rules of utils/muhurat.py (the same windows as /shubh-muhurat/).
Two activities have their own rules here:
  - haircut (kshaur): Muhurta Chintamani's kshaura nakshatras; Monday, Wednesday and Friday, the days families
    most commonly keep (the text also allows Thursday, which many homes avoid); no Rikta tithi, Shashthi, Ashtami,
    Purnima or Amavasya. Family custom comes first, and the page says so.
  - travel (yatra): Disha Shool by weekday, Rahu Kaal and Bhadra, with the good choghadiyas of the day.
"""
from datetime import timedelta

from django.core.cache import cache

from . import muhurat as mu

_N = mu._ns
KSHAUR = {
    "title": "Haircut / Shaving (Kshaur)",
    "items": "haircut, shaving, nail cutting",
    "nakshatras": _N("Ashwini", "Mrigashira", "Punarvasu", "Pushya", "Hasta", "Chitra", "Swati", "Jyeshtha",
                     "Shravana", "Dhanishta", "Shatabhisha", "Revati"),
    "weekdays": {1, 3, 5},
    "tithis": set(range(30)) - {5, 7, 14, 20, 22},       # no Shashthi, Ashtami (either paksha) or Purnima
    "avoid_panchak": False, "major": False, "level": "durable",
    "why": "Muhurta Chintamani's kshaura nakshatras; Monday, Wednesday or Friday; no Rikta tithi, Shashthi, Ashtami, "
           "Purnima or Amavasya.",
}

# slug -> (purpose key or special, English activity, Hindi activity, English search phrase, Hindi search phrase)
ACTIVITIES = {
    "baal-katwana": ("kshaur", "Haircut", "बाल कटवाना", "get a haircut", "बाल कटवाना"),
    "gaadi-kharidna": ("vehicle", "Buying a vehicle", "गाड़ी खरीदना", "buy a car or bike", "गाड़ी (कार, बाइक) खरीदना"),
    "sona-kharidna": ("gold", "Buying gold", "सोना खरीदना", "buy gold or jewellery", "सोना-चाँदी खरीदना"),
    "grih-pravesh": ("griha-pravesh", "Griha pravesh", "गृह प्रवेश", "do griha pravesh", "गृह प्रवेश करना"),
    "property-kharidna": ("property", "Buying property", "प्रॉपर्टी खरीदना", "buy a house or land", "मकान या ज़मीन खरीदना"),
    "naya-kaam-shuru": ("business", "Starting a new business", "नया काम शुरू करना", "start a new business or job",
                        "नया व्यापार या काम शुरू करना"),
    "mobile-kharidna": ("electronics", "Buying a mobile or electronics", "मोबाइल खरीदना", "buy a mobile, TV or laptop",
                        "मोबाइल, टीवी या लैपटॉप खरीदना"),
    "kapde-kharidna": ("clothes", "Buying new clothes", "नए कपड़े खरीदना", "buy or wear new clothes", "नए कपड़े खरीदना या पहनना"),
    "yatra": ("travel", "Travel", "यात्रा", "travel", "यात्रा पर निकलना"),
}
# Titles and descriptions in the words people type into Google (autocomplete, December 2026):
# "aaj baal katwana chahiye ya nahi", "aaj sona kharidna shubh hai ya nahi", "kya aaj gadi kharidne ka shubh din hai"...
# slug -> ((English title, Hindi title), (English description lead, Hindi description lead))
SEO = {
    "baal-katwana": (("Aaj Baal Katwana Chahiye Ya Nahi? Baal Katwane Ka Shubh Din",
                      "आज बाल कटवाना चाहिए या नहीं? बाल कटवाने का शुभ दिन"),
                     ("Should you get a haircut today? Today's answer, the reason, and the next favourable days for a haircut",
                      "आज बाल कटवाना चाहिए या नहीं: आज का जवाब, कारण, और बाल कटवाने के अगले अनुकूल दिन")),
    "gaadi-kharidna": (("Kya Aaj Gadi Kharidne Ka Shubh Din Hai? Gadi Kharidne Ka Shubh Muhurat",
                        "क्या आज गाड़ी खरीदने का शुभ दिन है? गाड़ी खरीदने का शुभ मुहूर्त"),
                       ("Is today good to buy a car, bike or scooty? Today's answer and the next shubh muhurat dates",
                        "आज गाड़ी (कार, बाइक, स्कूटी) लेना शुभ है या नहीं: आज का जवाब और अगले शुभ मुहूर्त")),
    "sona-kharidna": (("Aaj Sona Kharidna Shubh Hai Ya Nahi? Sona Kharidne Ka Shubh Din",
                       "आज सोना खरीदना शुभ है या नहीं? सोना खरीदने का शुभ दिन"),
                      ("Should you buy gold today? Today's answer, the reason and the next shubh days for gold and silver",
                       "आज सोना खरीदना चाहिए या नहीं: आज का जवाब, कारण और सोना-चाँदी खरीदने के अगले शुभ दिन")),
    "grih-pravesh": (("Griha Pravesh Aaj Ka Muhurat: Kya Aaj Griha Pravesh Kar Sakte Hain?",
                      "गृह प्रवेश आज का मुहूर्त: क्या आज गृह प्रवेश कर सकते हैं?"),
                     ("Can you do griha pravesh today? Today's answer and the next griha pravesh muhurat dates",
                      "क्या आज गृह प्रवेश कर सकते हैं: आज का जवाब और गृह प्रवेश के अगले शुभ मुहूर्त")),
    "property-kharidna": (("Kya Aaj Property Ya Zameen Kharidna Shubh Hai? Bhoomi Kharidne Ka Shubh Din",
                           "क्या आज प्रॉपर्टी या ज़मीन खरीदना शुभ है? भूमि खरीदने का शुभ दिन"),
                          ("Is today good to buy a house, flat or land? Today's answer and the next shubh dates",
                           "आज मकान, फ़्लैट या ज़मीन खरीदना शुभ है या नहीं: आज का जवाब और अगली शुभ तारीखें")),
    "naya-kaam-shuru": (("Naya Kaam Shuru Karne Ka Shubh Din: Kya Aaj Naya Business Shuru Karein?",
                         "नया काम शुरू करने का शुभ दिन: क्या आज नया व्यापार शुरू करें?"),
                        ("Is today good to start a new business or job? Today's answer and the next shubh dates",
                         "आज नया व्यापार या काम शुरू करना शुभ है या नहीं: आज का जवाब और अगली शुभ तारीखें")),
    "mobile-kharidna": (("Aaj Mobile Kharidna Chahiye Ya Nahi? Mobile, TV Kharidne Ka Shubh Din",
                         "आज मोबाइल खरीदना चाहिए या नहीं? मोबाइल, टीवी खरीदने का शुभ दिन"),
                        ("Should you buy a mobile, TV or laptop today? Today's answer and the next good days",
                         "आज मोबाइल, टीवी या लैपटॉप खरीदना चाहिए या नहीं: आज का जवाब और अगले अच्छे दिन")),
    "kapde-kharidna": (("Aaj Naye Kapde Pahan Sakte Hain? Naye Kapde Kharidne Ka Shubh Din",
                        "आज नए कपड़े पहन सकते हैं? नए कपड़े खरीदने का शुभ दिन"),
                       ("Can you wear or buy new clothes today? Today's answer and the next good days",
                        "आज नए कपड़े पहनना या खरीदना चाहिए या नहीं: आज का जवाब और अगले अच्छे दिन")),
    "yatra": (("Aaj Yatra Karna Chahiye Ya Nahi? Yatra Ke Liye Shubh Samay Aur Disha Shool",
               "आज यात्रा करना चाहिए या नहीं? यात्रा के लिए शुभ समय और दिशा शूल"),
              ("Should you travel today? Disha Shool, Rahu Kaal, what to eat before leaving and the good times to set out",
               "आज यात्रा करना शुभ है या नहीं: दिशा शूल, राहुकाल, क्या खाकर निकलें और निकलने का शुभ समय")),
}
WHY_HI = {
    "kshaur": "मुहूर्त चिन्तामणि के क्षौर नक्षत्र; सोम, बुध या शुक्रवार; रिक्ता तिथि, षष्ठी, अष्टमी, पूर्णिमा और अमावस्या नहीं।",
    "vehicle": "चर और लघु नक्षत्र चलने वाली चीज़ों के लिए; सोम, बुध, गुरु, शुक्रवार श्रेष्ठ।",
    "gold": "पुष्य नक्षत्र सोने का राजा है; गुरु-पुष्य, रवि-पुष्य, अक्षय तृतीया और धनतेरस सबसे शुभ।",
    "griha-pravesh": "स्थिर और मृदु नक्षत्र, शुभ तिथियाँ; खरमास, चातुर्मास, अधिक मास और ग्रहण वर्जित।",
    "property": "स्थिर नक्षत्र लम्बे समय की खरीद को स्थिरता देते हैं।",
    "business": "क्षिप्र, चर और मृदु नक्षत्र नए काम के लिए; शुभ वार।",
    "electronics": "चर और लघु नक्षत्र; बुध और शुक्रवार अच्छे।",
    "clothes": "बुध, गुरु और शुक्रवार नए कपड़े पहनने-खरीदने के लिए श्रेष्ठ।",
}
GOOD_CHOG = {"Amrit", "Shubh", "Labh", "Char"}


def rule_for(key):
    return KSHAUR if key == "kshaur" else mu.PURPOSES[key]


def _windows(key, start, end, lat, lon, tz):
    if key == "kshaur":
        return mu.find_muhurats("kshaur", start, end, lat, lon, tz, rule=KSHAUR)
    return mu.find_muhurats(key, start, end, lat, lon, tz)


def _by_day(rows):
    out = {}
    for w in rows:
        out.setdefault(w["date"], []).append(w)
    return out


def check(slug, d, lat, lon, tz, place=None):
    """{"today": {...}, "tomorrow": {...}, "next": [dates], "rule": rule} for one activity (cached 6 hours)."""
    key = f"shubh-check:v2:{slug}:{d.isoformat()}:{lat:.3f}:{lon:.3f}:{tz}"
    hit = cache.get(key)
    if hit is not None:
        return hit
    purpose = ACTIVITIES[slug][0]
    if purpose == "travel":
        out = _travel(d, place)
    else:
        rows = _by_day(_windows(purpose, d, d + timedelta(days=60), lat, lon, tz))
        days = {}
        for label, day in (("today", d), ("tomorrow", d + timedelta(days=1))):
            wins = rows.get(day, [])
            days[label] = {"date": day, "ok": bool(wins), "windows": [(w["start"], w["end"]) for w in wins][:4],
                           "reason": _reason(purpose, day, lat, lon, tz) if not wins else None}
        out = {**days, "next": [x for x in sorted(rows) if x > d + timedelta(days=1)][:6]}
    cache.set(key, out, 6 * 3600)
    return out


def _reason(purpose, day, lat, lon, tz):
    """Why a day is not good, in one line: [(English, Hindi)]."""
    rule = rule_for(purpose)
    blocked = mu.blocked_periods(day, day, mu.rule_level(rule), lat, lon, tz)
    if blocked:
        name = blocked[0][2]
        return (f"{name} is running; this work is traditionally not done until it ends.",
                f"{_hi(name)} चल रहा है; परम्परा से यह काम उसके बाद किया जाता है।")
    wd = (day.weekday() + 1) % 7
    if wd not in rule["weekdays"]:
        return (f"{mu.WEEKDAY_EN[wd]} is not among the days for this work.",
                f"{_hi(mu.WEEKDAY_EN[wd])} इस काम के दिनों में नहीं है।")
    info = (mu.day_segments(day, day, lat, lon, tz) or [{}])[0]
    segs = [x for x in info.get("segments") or [] if not info.get("sunset") or x["start"] < info["sunset"]]
    naks = list(dict.fromkeys(x["nak_name"] for x in segs))[:2]
    tithis = list(dict.fromkeys(x["tithi_name"] for x in segs))[:2]
    if naks:
        return (f"In daylight there is no nakshatra-tithi pair chosen for this work (nakshatra: {', '.join(naks)}; "
                f"tithi: {', '.join(tithis)}).",
                f"दिन में ऐसा नक्षत्र-तिथि मेल नहीं बनता जो इस काम के लिए चुना जाता है (नक्षत्र: "
                f"{', '.join(_hi(n) for n in naks)}; तिथि: {', '.join(_hi(t) for t in tithis)})।")
    return ("The day's nakshatra or tithi does not suit this work.", "दिन का नक्षत्र या तिथि इस काम के अनुकूल नहीं है।")


def _hi(text):
    from .abhi import _hi as hi
    return hi(text)


def _travel(d, place):
    from . import aaj_panchang as ap
    from . import day_periods
    out = {}
    for label, day in (("today", d), ("tomorrow", d + timedelta(days=1))):
        c = ap.city_day(place, day)
        per = day_periods.cached(place, day)
        rahu = c["rahu_kaal"]
        good = [(x["start"], x["end"], x["name"], x["name_hi"]) for x in per["choghadiya"]["day"]
                if x["name"] in GOOD_CHOG and not (x["start"] < rahu[1] and x["end"] > rahu[0])]
        bhadra = [x for x in c.get("cautions") or [] if x["key"].startswith("Bhadra")]
        out[label] = {"date": day, "ok": True, "shool": c["disha_shool"], "rahu": rahu, "good": good[:4],
                      "bhadra": [(x["start"], x["end"]) for x in bhadra]}
    out["next"] = []
    return out
