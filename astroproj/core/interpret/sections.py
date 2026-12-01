"""
Phase 5 sections of the paid report (docs/engine-upgrade-plan.md): "Your Top 10 Answers" front page, "Your time right
now", a 12-month month-by-month forecast, a personal remedies page, and "Your past, read from the chart". Also the
one-line teaser the free page shows under each topic. Everything is (English, Hindi) from templates/sections.json,
variants chosen by chart hash (compose.pick). Nothing here changes a judgement.

Classical basis, stated honestly:
    transits      the Gochara rule of good houses counted from the Moon sign, as commonly taught (Phaladeepika and
                  other texts give it; no chapter is cited here because it was not re-checked for this edition)
    gemstones     tradition, not BPHS. Only for the Lagna lord, a yogakaraka and strong functional benefics (lords of
                  the 5th and 9th that do not also rule the 6th, 8th or 12th), always with "consult before wearing"
    mantras       the planets' commonly used beej mantras (tradition)
"""
import re
from datetime import datetime, timedelta

import swisseph as swe

from ..pdf import i18n
from . import compose
from .compose import HI_ORD, HOUSE_MEANING, _house, _join, _month, _ord, library, pick


def _pl(p, lang):
    """Bare planet name: the section templates supply their own article."""
    return i18n.planet(p, lang)

SEVEN = ("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn")
SWE = {"Sun": swe.SUN, "Mars": swe.MARS, "Mercury": swe.MERCURY, "Jupiter": swe.JUPITER, "Venus": swe.VENUS,
       "Saturn": swe.SATURN, "Rahu": swe.TRUE_NODE}
# Gochara: houses from the Moon sign where a transit is counted favourable (as commonly taught)
GOOD_FROM_MOON = {"Sun": {3, 6, 10, 11}, "Mars": {3, 6, 11}, "Jupiter": {2, 5, 7, 9, 11}, "Saturn": {3, 6, 11},
                  "Rahu": {3, 6, 11}, "Venus": {1, 2, 3, 4, 5, 8, 9, 11, 12}, "Mercury": {2, 4, 6, 8, 10, 11}}
TRANSIT_WEIGHT = {"Jupiter": 2.0, "Saturn": 2.0, "Rahu": 1.0, "Mars": 1.0, "Sun": 0.5, "Venus": 0.5, "Mercury": 0.5}
GEM = {"Sun": ("Ruby", "माणिक्य"), "Moon": ("Pearl", "मोती"), "Mars": ("Red Coral", "मूँगा"),
       "Mercury": ("Emerald", "पन्ना"), "Jupiter": ("Yellow Sapphire", "पुखराज"), "Venus": ("Diamond or White Sapphire",
                                                                                         "हीरा या सफ़ेद पुखराज"),
       "Saturn": ("Blue Sapphire", "नीलम")}
GEM_WEAR = {"Sun": ("in gold, on the ring finger, on a Sunday morning", "सोने में, अनामिका में, रविवार की सुबह"),
            "Moon": ("in silver, on the little finger, on a Monday", "चाँदी में, कनिष्ठा में, सोमवार को"),
            "Mars": ("in gold or copper, on the ring finger, on a Tuesday", "सोने या ताँबे में, अनामिका में, मंगलवार को"),
            "Mercury": ("in gold, on the little finger, on a Wednesday", "सोने में, कनिष्ठा में, बुधवार को"),
            "Jupiter": ("in gold, on the index finger, on a Thursday", "सोने में, तर्जनी में, गुरुवार को"),
            "Venus": ("in silver or platinum, on the middle or ring finger, on a Friday",
                      "चाँदी या प्लैटिनम में, मध्यमा या अनामिका में, शुक्रवार को"),
            "Saturn": ("in silver or panchadhatu, on the middle finger, on a Saturday",
                       "चाँदी या पंचधातु में, मध्यमा में, शनिवार को")}
BEEJ = {"Sun": "Om Hraam Hreem Hraum Sah Suryaya Namah", "Moon": "Om Shraam Shreem Shraum Sah Chandraya Namah",
        "Mars": "Om Kraam Kreem Kraum Sah Bhaumaya Namah", "Mercury": "Om Braam Breem Braum Sah Budhaya Namah",
        "Jupiter": "Om Graam Greem Graum Sah Gurave Namah", "Venus": "Om Draam Dreem Draum Sah Shukraya Namah",
        "Saturn": "Om Praam Preem Praum Sah Shanaischaraya Namah", "Rahu": "Om Bhraam Bhreem Bhraum Sah Rahave Namah",
        "Ketu": "Om Sraam Sreem Sraum Sah Ketave Namah"}
BEEJ_HI = {"Sun": "ॐ ह्रां ह्रीं ह्रौं सः सूर्याय नमः", "Moon": "ॐ श्रां श्रीं श्रौं सः चन्द्राय नमः",
           "Mars": "ॐ क्रां क्रीं क्रौं सः भौमाय नमः", "Mercury": "ॐ ब्रां ब्रीं ब्रौं सः बुधाय नमः",
           "Jupiter": "ॐ ग्रां ग्रीं ग्रौं सः गुरवे नमः", "Venus": "ॐ द्रां द्रीं द्रौं सः शुक्राय नमः",
           "Saturn": "ॐ प्रां प्रीं प्रौं सः शनैश्चराय नमः", "Rahu": "ॐ भ्रां भ्रीं भ्रौं सः राहवे नमः",
           "Ketu": "ॐ स्रां स्रीं स्रौं सः केतवे नमः"}
DAY = {"Sun": ("Sunday", "रविवार"), "Moon": ("Monday", "सोमवार"), "Mars": ("Tuesday", "मंगलवार"),
       "Mercury": ("Wednesday", "बुधवार"), "Jupiter": ("Thursday", "गुरुवार"), "Venus": ("Friday", "शुक्रवार"),
       "Saturn": ("Saturday", "शनिवार"), "Rahu": ("Saturday", "शनिवार"), "Ketu": ("Tuesday", "मंगलवार")}
COLOUR = {"Sun": ("orange and red", "नारंगी और लाल"), "Moon": ("white and silver", "सफ़ेद और चाँदी"),
          "Mars": ("red", "लाल"), "Mercury": ("green", "हरा"), "Jupiter": ("yellow", "पीला"),
          "Venus": ("white and pastel shades", "सफ़ेद और हल्के रंग"), "Saturn": ("dark blue and black", "गहरा नीला और काला"),
          "Rahu": ("smoky grey", "धूसर"), "Ketu": ("mixed and earthy shades", "मिश्रित और मिट्टी के रंग")}
CHARITY = {"Sun": ("wheat and jaggery", "गेहूँ और गुड़"), "Moon": ("rice, milk or white cloth", "चावल, दूध या सफ़ेद वस्त्र"),
           "Mars": ("red lentils", "मसूर की दाल"), "Mercury": ("green gram", "हरी मूँग"),
           "Jupiter": ("chana dal, turmeric or books", "चने की दाल, हल्दी या पुस्तकें"),
           "Venus": ("white sweets, rice or clothes", "सफ़ेद मिठाई, चावल या वस्त्र"),
           "Saturn": ("black sesame, mustard oil or blankets", "काले तिल, सरसों का तेल या कम्बल"),
           "Rahu": ("blankets or food for the needy", "ज़रूरतमन्दों को कम्बल या भोजन"),
           "Ketu": ("blankets or food for stray animals", "आवारा पशुओं के लिए कम्बल या भोजन")}


# the plain area of a house for the month tips (final review 6: no "your 4th house matters")
MONTH_AREA = {1: ("your health and routine", "स्वास्थ्य और दिनचर्या"), 2: ("money and family", "धन और कुटुम्ब"),
              3: ("efforts and short trips", "प्रयास और छोटी यात्राओं"), 4: ("home and family", "घर और परिवार"),
              5: ("children and studies", "सन्तान और पढ़ाई"), 6: ("work and daily routine", "काम और दैनिक दिनचर्या"),
              7: ("partnership", "साझेदारी"), 8: ("joint money and paperwork", "साझा धन और कागज़ात"),
              9: ("travel, learning and elders", "यात्रा, विद्या और बड़ों"), 10: ("career", "करियर"),
              11: ("income and friends", "आय और मित्रों"), 12: ("expenses and travel", "व्यय और यात्रा")}


def L(key):
    return library("sections")[key]


def fill(t, ctx):
    return compose.fill(t, ctx)


def _end(t, lang):
    return compose._end(compose._cap(t), lang)


def _both(r, qid, slot, options, ctx_en, ctx_hi):
    v = pick(r, qid, slot, options)
    return fill(v[0], ctx_en), fill(v[1], ctx_hi)


def _tone(r, p):
    from .judge import strength_value
    v = strength_value(r, p) if p in SEVEN else 0.0
    return "good" if v >= 0.5 else "hard" if v <= -0.5 else "mixed"


def _areas(r, p, lang):
    i = 0 if lang == "en" else 1
    ruled = [h for h in range(1, 13) if r.lord(h) == p]
    hs = list(dict.fromkeys(ruled + [r.house_of(p)]))[:3]
    return "; ".join(HOUSE_MEANING[h][i] for h in hs)


def _sign_at(planet, d):
    jd = swe.julday(d.year, d.month, d.day, 12.0)
    return int(swe.calc_ut(jd, SWE[planet], swe.FLG_SWIEPH | swe.FLG_SIDEREAL)[0][0] // 30)


def _ad_at(r, d):
    for block in r.dashas:
        md = block.get("mahadasha") or {}
        if md.get("start_date") and md["start_date"] <= d < md["end_date"]:
            ad = next((a for a in block.get("antardashas") or [] if a["start_date"] <= d < a["end_date"]), None)
            return md, ad
    return None, None


# ------------------------------------------------------------------ "Your time right now"
def time_now(r, data):
    cur = data.get("current") or {}
    md, ad, pd = cur.get("md"), cur.get("ad"), cur.get("pd")
    if not md:
        return None
    moon = r.signs["Moon"]
    sat_h = (data["transits"]["Saturn"]["sign"] - moon) % 12 + 1
    jup_h = (data["transits"]["Jupiter"]["sign"] - moon) % 12 + 1
    shani = next((p for p in data.get("shani") or [] if p.get("running")), None)
    out = {}
    for lang in ("en", "hi"):
        i = 0 if lang == "en" else 1
        ctx = {"md": _pl(md["planet"], lang), "md_end": _month(md["end_date"], lang),
               "ad": _pl(ad["planet"], lang) if ad else "", "ad_end": _month(ad["end_date"], lang) if ad else "",
               "pd": _pl(pd["planet"], lang) if pd else "", "pd_end": _month(pd["end_date"], lang) if pd else "",
               "md_areas": _areas(r, md["planet"], lang), "ad_areas": _areas(r, ad["planet"], lang) if ad else "",
               "sat_h": _house(sat_h, lang), "jup_h": _house(jup_h, lang)}
        s = [fill(pick(r, "now", "md", L("now_md")[_tone(r, md["planet"])])[i], ctx)]
        if ad:
            s.append(fill(pick(r, "now", "ad", L("now_ad")[_tone(r, ad["planet"])])[i], ctx))
        if pd:
            s.append(fill(pick(r, "now", "pd", L("now_pd"))[i], ctx))
        s.append(fill(pick(r, "now", "jup", L("now_jupiter")["good" if jup_h in GOOD_FROM_MOON["Jupiter"] else
                                                               "mixed"])[i], ctx))
        if shani:
            kind = "sade_sati" if shani.get("kind") == "sade" else "dhaiya"
            ctx["shani_end"] = _month(datetime.combine(shani["end"], datetime.min.time()), lang)
            s.append(fill(pick(r, "now", "shani", L("now_shani")[kind])[i], ctx))
        else:
            s.append(fill(pick(r, "now", "sat", L("now_saturn")["good" if sat_h in GOOD_FROM_MOON["Saturn"] else
                                                                "mixed"])[i], ctx))
        s.append(fill(pick(r, "now", "do", L("now_do")[_tone(r, (ad or md)["planet"])])[i], ctx))
        out[lang] = " ".join(_end(x, lang) for x in s)
    return out["en"], out["hi"]


# ------------------------------------------------------------------ 12-month forecast
def forecast(r, now, months=12):
    moon = r.signs["Moon"]
    start = datetime(now.year, now.month, 15)
    rows = []
    prev = None
    for k in range(months):
        y, m = start.year + (start.month - 1 + k) // 12, (start.month - 1 + k) % 12 + 1
        d = datetime(y, m, 15)
        signs = {p: _sign_at(p, d) for p in TRANSIT_WEIGHT}
        score = 0.0
        for p, w in TRANSIT_WEIGHT.items():
            h = (signs[p] - moon) % 12 + 1
            score += w if h in GOOD_FROM_MOON[p] else -w / 2
        md, ad = _ad_at(r, d)
        lord = (ad or md or {}).get("planet")
        tone = _tone(r, lord) if lord else "mixed"
        score += {"good": 1.0, "mixed": 0.0, "hard": -1.0}[tone]
        rating = "good" if score >= 2.0 else "careful" if score <= -1.0 else "mixed"
        sun_h = (signs["Sun"] - r.asc) % 12 + 1
        changes = [p for p in ("Jupiter", "Saturn", "Rahu") if prev and prev[p] != signs[p]]
        row = {"year": y, "month": m, "rating": rating, "score": round(score, 2), "focus_house": sun_h,
               "dasha": lord, "changes": changes}
        texts = {}
        for lang in ("en", "hi"):
            i = 0 if lang == "en" else 1
            ctx = {"month": _month(d, lang), "focus": HOUSE_MEANING[sun_h][i], "area": MONTH_AREA[sun_h][i],
                   "lord": _pl(lord, lang) if lord else ""}
            parts = [fill(pick(r, f"fc{y}{m}", "head", L("month")[rating])[i], ctx)]
            for p in changes:
                h = (signs[p] - moon) % 12 + 1
                good = h in GOOD_FROM_MOON[p]
                cx = dict(ctx, planet=_pl(p, lang), sign=i18n.sign(signs[p], lang), h=_house(h, lang))
                parts.append(fill(pick(r, f"fc{y}{m}{p}", "chg", L("month_change")["good" if good else "mixed"])[i], cx))
            parts.append(fill(pick(r, f"fc{y}{m}", "tip", L("month_tip")[rating])[i], ctx))
            texts[lang] = " ".join(_end(x, lang) for x in parts)
        row["text"] = (texts["en"], texts["hi"])
        row["label"] = tuple(L("rating_label")[rating])
        rows.append(row)
        prev = signs
    return rows


# ------------------------------------------------------------------ personal remedies
def functional_benefics(r):
    """[(planet, reason_key)] that may be given a gemstone: the Lagna lord, a yogakaraka, and strong lords of the 5th
    and 9th that do not also rule the 6th, 8th or 12th (tradition)."""
    from .judge import strength_state, strength_value
    from ..utils.kundali_yogas import DUSTHANA
    out = []
    l1 = r.lord(1)
    out.append((l1, "lagna_lord"))
    kendra = {r.lord(h) for h in (4, 7, 10)}
    for p in {r.lord(h) for h in (5, 9)} & kendra:
        if p != l1 and p in SEVEN:
            out.append((p, "yogakaraka"))
    bad = {r.lord(h) for h in (6, 8, 12)}
    for h in (5, 9):
        p = r.lord(h)
        if p in [x for x, _ in out] or p not in SEVEN or p in bad:
            continue
        st = strength_state(r, p)
        if strength_value(r, p) >= 0 and r.house_of(p) not in DUSTHANA and not st.startswith("debilitated"):
            out.append((p, f"lord{h}"))
    return out


def remedies(r, life):
    """The personal remedies page: gemstones (restricted), mantras, day, colour and charity for the planets this
    report most often asks you to support."""
    from collections import Counter
    planets = Counter()
    for t in life["topics"]:
        for q in t["qa"]:
            p = (q.get("para_meta") or {}).get("remedy_planet")
            if p:
                planets[p] += 1
    support = [p for p, _ in planets.most_common(3)]
    gems = []
    for p, why in functional_benefics(r):
        reason = L("gem_reason")[why]
        gems.append({"planet": p, "gem": GEM[p], "wear": GEM_WEAR[p],
                     "why": (fill(reason[0], {"planet": _pl(p, "en")}), fill(reason[1], {"planet": _pl(p, "hi")})),
                     "extra_caution": tuple(L("gem_extra")) if p == "Saturn" else None})
    rows = []
    for p in support:
        rows.append({"planet": p, "count": planets[p], "mantra": (BEEJ[p], BEEJ_HI[p]), "day": DAY[p],
                     "colour": COLOUR[p], "charity": CHARITY[p],
                     "line": (fill(pick(r, "rem", p, L("support_line"))[0],
                                   {"planet": _pl(p, "en"), "n": str(planets[p]), "day": DAY[p][0],
                                    "charity": CHARITY[p][0], "colour": COLOUR[p][0]}),
                              fill(pick(r, "rem", p, L("support_line"))[1],
                                   {"planet": _pl(p, "hi"), "n": str(planets[p]), "day": DAY[p][1],
                                    "charity": CHARITY[p][1], "colour": COLOUR[p][1]}))})
    return {"gems": gems, "support": rows, "caution": tuple(L("gem_caution")), "note": tuple(L("remedy_note"))}


# ------------------------------------------------------------------ the past since age 15
def past(r, from_age=15):
    if not r.birth:
        return []
    floor = r.birth + timedelta(days=365.25 * from_age)
    out = []
    for block in r.dashas:
        md = block.get("mahadasha") or {}
        for ad in block.get("antardashas") or []:
            s, e = ad.get("start_date"), ad.get("end_date")
            if not s or not e or e <= floor or s >= r.now:
                continue
            s2, e2 = max(s, floor), min(e, r.now)
            a1 = max(from_age, int((s2 - r.birth).days / 365.25))
            a2 = int((e2 - r.birth).days / 365.25)
            tone = _tone(r, ad["planet"])
            texts = {}
            for lang in ("en", "hi"):
                i = 0 if lang == "en" else 1
                age = (f"age {a1}" if lang == "en" else f"आयु {a1}") if a1 == a2 else \
                    (f"age {a1}-{a2}" if lang == "en" else f"आयु {a1}-{a2}")
                ctx = {"start": _month(s2, lang), "end": _month(e2, lang), "age": age,
                       "md": _pl(md["planet"], lang), "ad": _pl(ad["planet"], lang),
                       "areas": _areas(r, ad["planet"], lang)}
                texts[lang] = _end(fill(pick(r, f"past{s.year}{ad['planet']}", "line", L("past_line")[tone])[i],
                                        ctx), lang)
            out.append({"md": md["planet"], "ad": ad["planet"], "start": s2, "end": e2, "age": (a1, a2),
                        "tone": tone, "text": (texts["en"], texts["hi"])})
    return out


# ------------------------------------------------------------------ Top 10 front page
TOP_YOUNG = ["marriage.when", "marriage.love", "career.when", "career.mode", "career.exams", "career.jobs",
             "wealth.accum", "education.when", "education.higher", "property.own", "health.vitality", "dashas.md",
             "children.when", "foreign.travel"]
TOP_OLDER = ["dashas.md", "career.legacy", "career.legacy_when", "career.when", "wealth.accum", "health.vitality",
             "health.care", "marriage.life", "marriage.when", "children.head", "children.when", "property.own",
             "foreign.settle", "yogas.main", "dashas.ad"]
# 65+ (final review 5): the current period, health and care, family harmony, legacy, wealth stability and property
TOP_SENIOR = ["dashas.md", "dashas.ad", "health.vitality", "health.care", "marriage.when", "marriage.life",
              "career.legacy", "career.legacy_when", "wealth.accum", "wealth.spend", "property.own", "children.when",
              "property.inherit", "children.head", "yogas.main"]
SENIOR_FROM = 65
NOT_FROM_60 = {"rivals.exams", "career.exams", "education.when", "education.higher"}
SPAN_RE = re.compile(r"[A-Z][a-z]{2} \d{4} to [A-Z][a-z]{2} \d{4}")
MAX_WINDOW_USES = 1          # owner review 1 Dec: no date range printed twice in the Top 10 (was 2)
HEALTH_NOTE = ("The same stretch also asks for extra rest, as the health answer explains",
               "स्वास्थ्य के उत्तर के अनुसार यही समय अधिक विश्राम भी माँगता है")


def _unframe(sentence):
    """The Top 10 page reads better without the 'In short,' kind of opener the paragraph frames add."""
    for fam in library("frames")["direct"].values():
        for en, hi in fam:
            for f in (en, hi):
                head = f.split("{")[0]
                if head.strip() and sentence.startswith(head) and not head.startswith(("Yes", "हाँ", "Not", "प्रबल")):
                    return compose._cap(sentence[len(head):])
    return sentence


def _next_window(r, t, q, uses):
    """The question re-answered with its next-best window not yet used twice, as (para, key); None if none."""
    facts = q.get("facts") or {}
    windows = facts["windows"] if "windows" in facts else (r.windows.get(t["key"]) or {}).get("kept") or []
    current = ((q.get("para_meta") or {}).get("window_keys") or [None])[0]
    for w in windows:
        if w.get("key") != current and uses[w.get("key")] < MAX_WINDOW_USES:
            res = compose.paragraph(r, t, dict(q, facts=dict(facts, windows=[w])), set())
            if res:
                return res[0], w.get("key")
    return None


def top10(r, life, concerns=(), question=""):
    """The ten answers that matter most: the customer's chosen concerns first (owner review 1 Dec 2026), then the
    questions that matter at their age. The concern of the question they typed goes first of all, so its answer
    keeps its dates when another concern's answer falls in the same period (live check 1 Dec: "faisla kab?" lost
    its timing to the career answer)."""
    from collections import Counter
    from .concerns import CONCERN_QIDS, PER_CONCERN, match
    asked = match(question, concerns) if question else None
    if asked:
        concerns = [asked] + [c for c in concerns or () if c != asked]
    by = {q.get("qid"): (t, q) for t in life["topics"] for q in t["qa"] if q.get("qid") and q.get("para")}
    age = r.age if r.age is not None else 30
    order = TOP_YOUNG if age < 40 else TOP_OLDER if age < SENIOR_FROM else TOP_SENIOR
    banned = NOT_FROM_60 if age >= 60 else set()
    health = compose.health_keys(r)
    uses, out, per, done, printed = Counter(), [], Counter(), set(), set()
    # each chosen concern's questions first, most direct first, PER_CONCERN of them; then the age order
    plan = [(qid, c) for c in concerns or () for qid in CONCERN_QIDS.get(c, [])]
    plan += [(qid, None) for qid in list(order) + [k for k in by if k not in order]]
    for qid, concern in plan:
        if len(out) >= 10:
            break
        if qid not in by or qid in banned or qid in done or (concern and per[concern] >= PER_CONCERN):
            continue
        t, q = by[qid]
        para = q["para"]
        key = ((q.get("para_meta") or {}).get("window_keys") or [None])[0]
        if key and uses[key] >= MAX_WINDOW_USES:
            continue          # owner review 1 Dec: leave it out rather than print the same dates again, or other
                              # dates than the full answer in chapter 4 gives (the old next-window swap did that)
        first = [_unframe(compose.sentences(para[0])[0]), _unframe(compose.sentences(para[1])[0])]
        spans = set(SPAN_RE.findall(first[0]))
        if spans & printed:           # the same months already printed by another answer (e.g. the current period)
            continue
        printed |= spans
        if key and key in health and t["key"] != "health":
            first = [f"{first[0]} {_end(HEALTH_NOTE[0], 'en')}", f"{first[1]} {_end(HEALTH_NOTE[1], 'hi')}"]
        if key:
            uses[key] += 1
        out.append({"qid": qid, "topic": t["title"], "q": q["q"], "a": tuple(first), "window": key})
        done.add(qid)
        if concern:
            per[concern] += 1
    return out


# ------------------------------------------------------------------ free page teaser
def teasers(r, life):
    for t in life["topics"]:
        paras = [q for q in t["qa"] if q.get("para")]
        if not paras:
            continue
        p = (paras[0].get("para_meta") or {}).get("remedy_planet") or "Jupiter"
        n = str(len(paras))
        t["teaser"] = (fill(pick(r, t["key"], "teaser", L("teaser"))[0], {"n": n, "planet": _pl(p, "en")}),
                       fill(pick(r, t["key"], "teaser", L("teaser"))[1], {"n": n, "planet": _pl(p, "hi")}))


def build(r, data, life, now, concerns=(), question=""):
    """All Phase 5 sections for the paid PDF, plus the page teasers (added to life["topics"]). ``concerns`` and
    ``question`` are the customer's own (Kundali.concern_list(), Kundali.question)."""
    from .concerns import your_question
    teasers(r, life)
    return {"top10": top10(r, life, concerns, question), "now": time_now(r, data),
            "forecast": forecast(r, now.replace(tzinfo=None)), "remedies": remedies(r, life), "past": past(r),
            "question": your_question(life, question, concerns)}
