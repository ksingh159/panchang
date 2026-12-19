# core/utils/gemstones.py
"""
Gemstones (ratna) by the chart: the gem per planet from Jataka Parijata 2.21, chosen by BPHS house lordship.

The rule used is the common Parashari one for functional benefics, read from the Lagna:
    lagna lord          -> "life stone" (जीवन रत्न), the first choice
    5th lord, 9th lord  -> "punya" and "bhagya" stones (trikona lords), supportive
    lords of 6, 8, 12   -> avoid, unless the same planet also rules the Lagna, 5th or 9th
    the rest            -> not needed by default
    Rahu, Ketu          -> never recommended automatically: only after a full reading by an astrologer

On a person's own chart (recommend()) it then checks where each candidate sits (6th/8th/12th house: care), how strong it
is (strong: less need; weak: the tradition uses the stone to support it) and the running Mahadasha/Antardasha.

What this module never does: promise results, push a costly stone where a free remedy (mantra, daan) is the classical
answer, suggest an uncertified stone, or link to a seller (no affiliate links: the owner chose not to earn from gems). Every gem carries what to check before buying and how it is faked or treated.
"""
from .kundali_yogas import LORD

SIGNS = [("Aries", "मेष"), ("Taurus", "वृषभ"), ("Gemini", "मिथुन"), ("Cancer", "कर्क"), ("Leo", "सिंह"),
         ("Virgo", "कन्या"), ("Libra", "तुला"), ("Scorpio", "वृश्चिक"), ("Sagittarius", "धनु"), ("Capricorn", "मकर"),
         ("Aquarius", "कुम्भ"), ("Pisces", "मीन")]
SIGN_SLUGS = ["mesh", "vrishabh", "mithun", "kark", "simha", "kanya", "tula", "vrishchik", "dhanu", "makar", "kumbh",
              "meen"]
PLANET = {"Sun": ("Sun", "सूर्य"), "Moon": ("Moon", "चन्द्रमा"), "Mars": ("Mars", "मंगल"), "Mercury": ("Mercury", "बुध"),
          "Jupiter": ("Jupiter", "गुरु (बृहस्पति)"), "Venus": ("Venus", "शुक्र"), "Saturn": ("Saturn", "शनि"),
          "Rahu": ("Rahu", "राहु"), "Ketu": ("Ketu", "केतु")}
SEVEN = ("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn")
DUSTHANA = (6, 8, 12)
TRIKONA = (1, 5, 9)

P = lambda en, hi: (en, hi)  # noqa: E731

# The navaratna. "check": how the stone is commonly faked or treated, so the buyer knows what the lab report must say.
GEMS = {
    "Sun": {
        "slug": "ruby", "name": P("Ruby", "माणिक्य (माणिक)"), "colour": P("red", "लाल"),
        "upratna": P("red garnet (tamda)", "तामड़ा (लाल गार्नेट)"),
        "metal": P("gold or copper", "सोना या ताँबा"), "finger": P("ring finger", "अनामिका"),
        "day": P("Sunday, in the first hora after sunrise", "रविवार, सूर्योदय के बाद पहली होरा में"),
        "mantra": "ॐ ह्रां ह्रीं ह्रौं सः सूर्याय नमः",
        "daan": P("wheat, jaggery, copper, red cloth on Sunday", "रविवार को गेहूँ, गुड़, ताँबा, लाल वस्त्र"),
        "check": P("Many rubies on sale are lead-glass filled (they look clean but are mostly glass) or synthetic; "
                   "heating is common. The report must say natural ruby and name any treatment.",
                   "बाज़ार में बहुत से माणिक लेड-ग्लास भरे होते हैं (साफ़ दिखते हैं पर अधिकतर काँच) या कृत्रिम; गर्म करना (heat) "
                   "आम है। रिपोर्ट में 'natural ruby' और हर उपचार (treatment) लिखा होना चाहिए।"),
    },
    "Moon": {
        "slug": "pearl", "name": P("Pearl", "मोती"), "colour": P("white", "सफ़ेद"),
        "upratna": P("moonstone (chandrakant mani)", "चन्द्रकान्त मणि (मूनस्टोन)"),
        "metal": P("silver", "चाँदी"), "finger": P("little finger", "कनिष्ठा"),
        "day": P("Monday, in the first hora after sunrise", "सोमवार, सूर्योदय के बाद पहली होरा में"),
        "mantra": "ॐ श्रां श्रीं श्रौं सः चन्द्रमसे नमः",
        "daan": P("rice, milk, white cloth on Monday", "सोमवार को चावल, दूध, सफ़ेद वस्त्र"),
        "check": P("Almost all pearls sold are cultured; natural pearls are rare and costly. Glass and plastic imitations "
                   "and dyed pearls are common. The report must say natural or cultured.",
                   "बिकने वाले लगभग सभी मोती 'कल्चर्ड' होते हैं; प्राकृतिक मोती दुर्लभ और महँगे हैं। काँच-प्लास्टिक की नकल और रंगे "
                   "मोती आम हैं। रिपोर्ट में natural या cultured साफ़ लिखा हो।"),
    },
    "Mars": {
        "slug": "red-coral", "name": P("Red coral", "मूंगा"), "colour": P("red-orange", "लाल-नारंगी"),
        "upratna": P("carnelian (lal akik)", "लाल अकीक (कार्नेलियन)"),
        "metal": P("gold or copper", "सोना या ताँबा"), "finger": P("ring finger", "अनामिका"),
        "day": P("Tuesday, in the first hora after sunrise", "मंगलवार, सूर्योदय के बाद पहली होरा में"),
        "mantra": "ॐ क्रां क्रीं क्रौं सः भौमाय नमः",
        "daan": P("red lentils (masoor), jaggery, red cloth on Tuesday", "मंगलवार को मसूर दाल, गुड़, लाल वस्त्र"),
        "check": P("Dyed coral, 'reconstituted' (powder and resin) coral and glass or plastic imitations are common. "
                   "The report must say natural coral, undyed.",
                   "रंगा हुआ मूंगा, पाउडर-रेज़िन से बना 'रीकॉन्स्टिट्यूटेड' मूंगा और काँच-प्लास्टिक की नकल आम हैं। रिपोर्ट में "
                   "natural, बिना रंग (undyed) लिखा हो।"),
    },
    "Mercury": {
        "slug": "emerald", "name": P("Emerald", "पन्ना"), "colour": P("green", "हरा"),
        "upratna": P("peridot (zabarjad)", "ज़बरजद (पेरिडॉट)"),
        "metal": P("gold", "सोना"), "finger": P("little finger", "कनिष्ठा"),
        "day": P("Wednesday, in the first hora after sunrise", "बुधवार, सूर्योदय के बाद पहली होरा में"),
        "mantra": "ॐ ब्रां ब्रीं ब्रौं सः बुधाय नमः",
        "daan": P("green moong, green cloth on Wednesday", "बुधवार को हरी मूंग, हरा वस्त्र"),
        "check": P("Nearly every emerald is oiled or resin-filled to hide cracks; heavy filling lowers its worth. "
                   "Synthetic emeralds are common. The report must say natural and the level of clarity enhancement.",
                   "लगभग हर पन्ने में दरारें छिपाने के लिए तेल या रेज़िन भरा जाता है; ज़्यादा भराव से कीमत घटती है। कृत्रिम पन्ना आम है। "
                   "रिपोर्ट में natural और भराव (clarity enhancement) का स्तर लिखा हो।"),
    },
    "Jupiter": {
        "slug": "yellow-sapphire", "name": P("Yellow sapphire", "पुखराज"), "colour": P("yellow", "पीला"),
        "upratna": P("yellow topaz (sold as a topaz, not as pukhraj)", "पीला टोपाज़ (टोपाज़ के नाम से, पुखराज बताकर नहीं)"),
        "metal": P("gold", "सोना"), "finger": P("index finger", "तर्जनी"),
        "day": P("Thursday, in the first hora after sunrise", "गुरुवार, सूर्योदय के बाद पहली होरा में"),
        "mantra": "ॐ ग्रां ग्रीं ग्रौं सः गुरवे नमः",
        "daan": P("chana dal, turmeric, yellow cloth on Thursday", "गुरुवार को चने की दाल, हल्दी, पीला वस्त्र"),
        "check": P("Yellow topaz and citrine are often sold as pukhraj. Real yellow sapphire is often heated or "
                   "beryllium-diffused. The report must say natural yellow sapphire (corundum) and any treatment.",
                   "पीला टोपाज़ और सुनैला अक्सर 'पुखराज' बताकर बेचे जाते हैं। असली पीला नीलम (सैफ़ायर) भी अक्सर गर्म या "
                   "बेरिलियम से रंगा होता है। रिपोर्ट में natural yellow sapphire (corundum) और उपचार लिखा हो।"),
    },
    "Venus": {
        "slug": "diamond", "name": P("Diamond", "हीरा"), "colour": P("white", "सफ़ेद"),
        "upratna": P("white zircon (jarkan)", "जरकन (सफ़ेद ज़िरकॉन)"),
        "metal": P("silver, platinum or white gold", "चाँदी, प्लैटिनम या सफ़ेद सोना"), "finger": P("middle finger", "मध्यमा"),
        "day": P("Friday, in the first hora after sunrise", "शुक्रवार, सूर्योदय के बाद पहली होरा में"),
        "mantra": "ॐ द्रां द्रीं द्रौं सः शुक्राय नमः",
        "daan": P("rice, sugar, white cloth on Friday", "शुक्रवार को चावल, चीनी, सफ़ेद वस्त्र"),
        "check": P("Lab-grown diamonds (CVD, HPHT) are chemically diamond and now cheap; only a lab report tells them "
                   "apart. The report must say natural diamond.",
                   "लैब में बने हीरे (CVD, HPHT) रासायनिक रूप से हीरा ही हैं और अब सस्ते हैं; इन्हें केवल लैब रिपोर्ट से पहचाना जा "
                   "सकता है। रिपोर्ट में natural diamond लिखा हो।"),
    },
    "Saturn": {
        "slug": "blue-sapphire", "name": P("Blue sapphire", "नीलम"), "colour": P("blue", "नीला"),
        "upratna": P("amethyst (jamuniya)", "जामुनिया (एमेथिस्ट)"),
        "metal": P("silver or panchdhatu", "चाँदी या पंचधातु"), "finger": P("middle finger", "मध्यमा"),
        "day": P("Saturday, in the first hora after sunrise", "शनिवार, सूर्योदय के बाद पहली होरा में"),
        "mantra": "ॐ प्रां प्रीं प्रौं सः शनैश्चराय नमः",
        "daan": P("black sesame, mustard oil, black cloth on Saturday", "शनिवार को काले तिल, सरसों का तेल, काला वस्त्र"),
        "check": P("Heated, diffusion-treated and glass-filled blue sapphires and synthetics are common; tanzanite, iolite "
                   "and blue spinel are sold as neelam. The report must say natural sapphire and name any treatment.",
                   "गर्म किया, डिफ़्यूज़न से रंगा और काँच भरा नीलम तथा कृत्रिम नीलम आम हैं; तंज़ानाइट, आयोलाइट और नीला स्पिनेल नीलम "
                   "बताकर बिकते हैं। रिपोर्ट में natural sapphire और हर उपचार लिखा हो।"),
    },
    "Rahu": {
        "slug": "hessonite", "name": P("Hessonite", "गोमेद"), "colour": P("honey-brown", "शहद जैसा भूरा"),
        "upratna": P("none in common use: mantra and daan instead", "प्रचलित कोई नहीं: इसकी जगह मंत्र और दान"),
        "metal": P("silver or panchdhatu", "चाँदी या पंचधातु"), "finger": P("middle finger", "मध्यमा"),
        "day": P("Saturday; Rahu has no hora, custom is the evening", "शनिवार; राहु की होरा नहीं होती, प्रचलन संध्या का"),
        "mantra": "ॐ भ्रां भ्रीं भ्रौं सः राहवे नमः",
        "daan": P("black sesame, blanket, coconut on Saturday", "शनिवार को काले तिल, कम्बल, नारियल"),
        "check": P("Glass and synthetic imitations are common; real gomed is hessonite garnet. The report must say "
                   "natural hessonite garnet.",
                   "काँच और कृत्रिम नकल आम है; असली गोमेद 'हेसोनाइट गार्नेट' है। रिपोर्ट में natural hessonite garnet लिखा हो।"),
    },
    "Ketu": {
        "slug": "cats-eye", "name": P("Cat's eye", "लहसुनिया"), "colour": P("grey-green with a line of light", "धारी वाला हरा-भूरा"),
        "upratna": P("none in common use: mantra and daan instead", "प्रचलित कोई नहीं: इसकी जगह मंत्र और दान"),
        "metal": P("silver or panchdhatu", "चाँदी या पंचधातु"), "finger": P("little finger", "कनिष्ठा"),
        "day": P("Tuesday; Ketu has no hora, custom is the evening", "मंगलवार; केतु की होरा नहीं होती, प्रचलन संध्या का"),
        "mantra": "ॐ स्रां स्रीं स्रौं सः केतवे नमः",
        "daan": P("blanket, sesame, a multicoloured cloth on Tuesday", "मंगलवार को कम्बल, तिल, चितकबरा वस्त्र"),
        "check": P("Fibre-optic glass imitations and quartz cat's eye are sold as lehsunia; the real one is chrysoberyl "
                   "cat's eye. The report must say natural chrysoberyl.",
                   "फ़ाइबर-ऑप्टिक काँच और क्वार्ट्ज़ कैट्स आई को लहसुनिया बताकर बेचा जाता है; असली 'क्राइसोबेरिल कैट्स आई' है। "
                   "रिपोर्ट में natural chrysoberyl लिखा हो।"),
    },
}
ORDER = ("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu")
BY_SLUG = {g["slug"]: p for p, g in GEMS.items()}

# Independent labs whose reports can be checked online by report number.
# (name, homepage or None). Plain reference links so a reader can check a report number at the lab itself.
LABS = [
    ("GIA (Gemological Institute of America), Mumbai", "https://www.gia.edu/"),
    ("IGI (International Gemological Institute), Mumbai", "https://www.igi.org/"),
    ("GII (Gemmological Institute of India), Mumbai", "https://www.giionline.com/"),
    ("GTL Jaipur (Gem Testing Laboratory, run by GJEPC)", None),
]

ROLE = {
    "life": P("Life stone (Lagna lord)", "जीवन रत्न (लग्नेश)"),
    "punya": P("Punya stone (5th lord)", "पुण्य रत्न (पंचमेश)"),
    "bhagya": P("Bhagya stone (9th lord)", "भाग्य रत्न (नवमेश)"),
}


def lords(asc):
    """{house: planet} for a Lagna sign index (0 = Aries)."""
    return {h: LORD[(asc + h - 1) % 12] for h in range(1, 13)}


def _houses_owned(asc):
    out = {}
    for h, p in lords(asc).items():
        out.setdefault(p, []).append(h)
    return out


def for_lagna(asc):
    """The classical choice for a Lagna (or, read the same way, for a Moon sign).

    {"good": [{"planet", "role", "houses", "yogakaraka", "mixed"}], "avoid": [{"planet", "houses"}],
     "neutral": [planet, ...]}"""
    owned = _houses_owned(asc)
    L = lords(asc)
    good, seen = [], set()
    for role, h in (("life", 1), ("punya", 5), ("bhagya", 9)):
        p = L[h]
        if p in seen:
            continue
        seen.add(p)
        hs = sorted(owned[p])
        good.append({"planet": p, "role": role, "houses": hs,
                     "yogakaraka": any(x in (4, 7, 10) for x in hs) and any(x in (5, 9) for x in hs),
                     "mixed": role != "life" and any(x in DUSTHANA for x in hs)})
    avoid = [{"planet": p, "houses": sorted(owned[p])} for p in SEVEN
             if p not in seen and any(x in DUSTHANA for x in owned.get(p, []))]
    neutral = [p for p in SEVEN if p not in seen and p not in {a["planet"] for a in avoid}]
    return {"good": good, "avoid": avoid, "neutral": neutral}


def _ord(h, hindi):
    return f"{h}{'वें' if hindi else ('st' if h == 1 else 'nd' if h == 2 else 'rd' if h == 3 else 'th')}"


def houses_text(hs, hindi):
    return (", ".join(str(h) for h in hs) + (" भाव" if hindi else (" house" if len(hs) == 1 else " houses")))


def _running(dashas, now):
    md = ad = None
    for block in dashas or []:
        m = block.get("mahadasha") or {}
        if m.get("start_date") and m["start_date"] <= now < m["end_date"]:
            md = m.get("planet")
            ad = next((a.get("planet") for a in block.get("antardashas") or []
                       if a["start_date"] <= now < a["end_date"]), None)
    return md, ad


def recommend(r):
    """The stones for one chart (a life_questions.Reading): the Lagna rule, then this chart's placements, strength and
    running dasha. Returns {"lagna", "pick", "good": [...], "avoid": [...], "dasha": (md, ad), "notes": [(en, hi)]}"""
    base = for_lagna(r.asc)
    md, ad = _running(r.dashas, r.now)
    good = []
    for g in base["good"]:
        p = g["planet"]
        house = r.house_of(p)
        score, _label = r.strength(p)
        notes = []
        if house in DUSTHANA:
            notes.append(P(f"{PLANET[p][0]} sits in your {_ord(house, False)} house (6th, 8th or 12th): many astrologers "
                           "advise against strengthening it with a stone. Ask before wearing.",
                           f"{PLANET[p][1]} आपके {_ord(house, True)} भाव (6, 8 या 12) में है: कई ज्योतिषी ऐसे ग्रह का रत्न पहनने से "
                           "मना करते हैं। पहनने से पहले किसी अनुभवी ज्योतिषी से पूछें।"))
        if score >= 1:
            notes.append(P(f"{PLANET[p][0]} is already strong in your chart, so the need for its stone is lower.",
                           f"{PLANET[p][1]} आपकी कुंडली में पहले से बलवान है, इसलिए इसके रत्न की आवश्यकता कम है।"))
        elif score < 0 and house not in DUSTHANA:
            notes.append(P(f"{PLANET[p][0]} is weak in your chart; the tradition uses its stone to support it.",
                           f"{PLANET[p][1]} आपकी कुंडली में कमज़ोर है; परम्परा में इसे सहारा देने के लिए इसका रत्न पहना जाता है।"))
        if g["mixed"]:
            notes.append(P(f"It also rules the {houses_text([h for h in g['houses'] if h in DUSTHANA], False)}, so the "
                           "result is mixed: wear it only if a reading of the whole chart agrees.",
                           f"यह {houses_text([h for h in g['houses'] if h in DUSTHANA], True)} का भी स्वामी है, इसलिए फल मिश्रित है: "
                           "पूरी कुंडली देखकर ही पहनें।"))
        if p in (md, ad):
            which = P("Mahadasha", "महादशा") if p == md else P("Antardasha", "अन्तर्दशा")
            notes.append(P(f"Its {which[0]} is running now, so this stone is the most relevant one at present.",
                           f"अभी इसकी {which[1]} चल रही है, इसलिए इस समय यही रत्न सबसे प्रासंगिक है।"))
        good.append(dict(g, house=house, strength=score, notes=notes, caution=house in DUSTHANA or g["mixed"],
                         now=p in (md, ad)))
    # the first pick, among stones that need no caution: one whose planet is not already strong comes first, and
    # among those the running dasha's, then the life stone; a strong planet's stone only when nothing else is left
    clean = [g for g in good if not g["caution"]]
    clean.sort(key=lambda g: (g["strength"] >= 1, not g["now"]))
    pick = clean[0] if clean else None
    avoid = []
    for a in base["avoid"]:
        a = dict(a)
        a["now"] = a["planet"] in (md, ad)
        avoid.append(a)
    notes = []
    for p in (md, ad):
        if p in ("Rahu", "Ketu"):
            notes.append(P(f"A {PLANET[p][0]} period is running. Rahu and Ketu stones (gomed, lehsunia) are worn only "
                           "after a full reading by an astrologer; mantra and daan are the safe remedy.",
                           f"अभी {PLANET[p][1]} की दशा चल रही है। राहु-केतु के रत्न (गोमेद, लहसुनिया) केवल पूरी कुंडली दिखाकर "
                           "अनुभवी ज्योतिषी की सलाह से पहने जाते हैं; मंत्र और दान सुरक्षित उपाय हैं।"))
            break
    if not pick:
        notes.append(P("Every candidate stone needs care in your chart, so no stone is suggested without a full reading. "
                       "The mantras and daan below are the classical remedy and cost nothing.",
                       "आपकी कुंडली में हर संभावित रत्न पर सावधानी चाहिए, इसलिए पूरी कुंडली देखे बिना कोई रत्न नहीं सुझाया गया। "
                       "नीचे दिए मंत्र और दान शास्त्रीय उपाय हैं और इनमें कोई खर्च नहीं।"))
    return {"lagna": r.asc, "pick": pick, "good": good, "avoid": avoid, "neutral": base["neutral"],
            "dasha": (md, ad), "notes": notes}


def gem(planet):
    return GEMS[planet]



def _dates_pairs(planet, place):
    from datetime import date
    from ..pdf import i18n
    from .gem_facts import wearing_dates
    out = []
    for x in wearing_dates(planet, place, date.today()):
        out.append({"date": x["date"], "best": x["best"],
                    "nakshatra": (x["nakshatra"], i18n.nakshatra(x["nakshatra"], "hi")),
                    "time": f"{x['sunrise']:%H:%M}–{x['hora_end']:%H:%M}" if planet in SEVEN else None})
    return out


def page_data(res, place=None):
    """recommend()'s result as (English, Hindi) pairs for the kundali page (templates use |pick). Wearing dates are
    for `place` (a cities entry; Varanasi by default)."""
    from . import cities
    from .gem_facts import FACTS
    place = place or cities.get(cities.DEFAULT)

    def row(p, extra=None):
        x, f = GEMS[p], FACTS[p]
        w = f["weight"]
        d = {"planet": PLANET[p], "name": x["name"], "slug": x["slug"], "upratna": x["upratna"], "metal": x["metal"],
             "finger": x["finger"], "day": x["day"], "mantra": x["mantra"], "daan": x["daan"], "check": x["check"],
             "sanskrit": f["sanskrit"], "trade": f["colour"],
             "origins": (" · ".join(o[0] for o in f["origins"]), " · ".join(o[1] for o in f["origins"])),
             "weight": ((f"{w[0]}-{w[1]} ratti ({w[0] * 0.91:.1f}-{w[1] * 0.91:.1f} carat)",
                         f"{w[0]}-{w[1]} रत्ती ({w[0] * 0.91:.1f}-{w[1] * 0.91:.1f} कैरेट)") if w else f["weight_note"])}
        d.update(extra or {})
        return d
    good = [row(g["planet"], {"role": ROLE[g["role"]], "notes": g["notes"], "caution": g["caution"], "now": g["now"],
                              "houses": (houses_text(g["houses"], False), houses_text(g["houses"], True)),
                              "pick": res["pick"] is g})
            for g in res["good"]]
    for x in good:                                    # dates only for the stones we actually suggest
        x["dates"] = [] if x["caution"] else _dates_pairs(next(p for p in GEMS if GEMS[p]["slug"] == x["slug"]), place)
    avoid = [row(a["planet"], {"houses": (houses_text(a["houses"], False), houses_text(a["houses"], True)),
                               "now": a["now"]}) for a in res["avoid"]]
    return {"lagna": SIGNS[res["lagna"]], "lagna_slug": SIGN_SLUGS[res["lagna"]], "good": good, "avoid": avoid,
            "pick": next((g for g in good if g["pick"]), None), "notes": res["notes"], "place": place["name"]}
