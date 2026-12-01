# core/utils/life_questions.py
"""
Plain answers to the questions people actually ask of a kundali: marriage, career, business, money, rivals,
property, children, education, foreign lands, health, personality, yogas and doshas, and the dasha periods.

Nothing here is a new calculation engine. Every answer is read from what the site already computes:
    kundali_houses.houses()        the twelve houses, each scored from its lord, occupants, aspects, karaka and varga
    kundali_yogas.find_yogas()     yogas with their strength;  planet_strength() for dignity / combustion / retrograde
    dosha_remedies.mangal_dosha()  Mangal Dosha with its parihara
    the saved Vimshottari dashas   for "when"; marriage also uses the Jupiter-Saturn double transit

Each topic says what basis it rests on, in three kinds (``basis``):
    "classical"  a rule from a named text, cited only where the citation is one the site already relies on
    "tradition"  a rule commonly taught in Parashari practice, with no single verse to cite
    "editorial"  the site's own way of weighing several indications together (e.g. the support levels)
Timing is always a probable period with the dasha (and transit) that supports it, never a date.

All text is (English, Hindi) pairs from the same rule results. Wording follows the site's rule: indications
"raise the chance", they do not promise; nothing frightening, nothing medical.
"""
from datetime import datetime, timedelta

import swisseph as swe

from ..pdf import i18n
from . import kundali_houses as kh
from .kundali_yogas import (DEBIL, EXALT, HOUSE_TOPIC, HI_ORD, KENDRA, LORD, OWN, SEVEN, SPECIAL_ASPECTS, TRIKONA,
                            DUSTHANA, Chart, _count, _ord, planet_strength)

NINE = SEVEN + ("Rahu", "Ketu")
UPACHAYA = {3, 6, 10, 11}
# the main house a topic's timing window should touch (rank tie-break in Reading.periods)
TIMING_HOUSE = {"marriage": 7, "career": 10, "business": 7, "wealth": 11, "rivals": 6, "property": 4, "children": 5,
                "education": 5, "foreign": 12, "health": 6}
GENTLE = {"Jupiter", "Venus", "Mercury"}
HARSH = {"Sun", "Mars", "Saturn", "Rahu", "Ketu"}


# ----------------------------------------------------------------- small words
def _pl(p, lang):
    return i18n.planet(p, lang)


def _sg(s, lang):
    return i18n.sign(s, lang)


def _hen(n):
    return f"{_ord(n)} house"


def _hhi(n):
    return f"{HI_ORD[n]} भाव"


def _and(items, lang):
    items = [i for i in items if i]
    if not items:
        return ""
    if len(items) == 1:
        return items[0]
    return ", ".join(items[:-1]) + (" and " if lang == "en" else " और ") + items[-1]


def _pls(ps, lang):
    return _and([_pl(p, lang) for p in ps], lang)


def _cap(t):
    return t[:1].upper() + t[1:]


def pair(en, hi):
    return (en, hi)


MONTHS_HI = ["जन.", "फर.", "मार्च", "अप्रै.", "मई", "जून", "जुला.", "अग.", "सित.", "अक्टू.", "नव.", "दिस."]


def _when(d, lang):
    return d.strftime("%b %Y") if lang == "en" else f"{MONTHS_HI[d.month - 1]} {d.year}"


# Support levels (editorial): the sum of the indications for a topic, read as words
def level(score):
    if score >= 4:
        return "strong", pair("strong support", "प्रबल अनुकूलता")
    if score >= 1:
        return "good", pair("good support", "अच्छी अनुकूलता")
    if score >= -1:
        return "mixed", pair("mixed indications", "मिश्रित संकेत")
    return "care", pair("a need for patience and effort", "धैर्य और परिश्रम की आवश्यकता")


# ----------------------------------------------------------------- the chart, read once
class Reading:
    def __init__(self, signs, lons, asc, asc_lon=None, retro=(), dashas=(), birth=None, now=None, kind="groom",
                 mangal=None, yogas=(), houses=None, moon_nak=None, gana=None, birth_panchang=None, profile=None,
                 gate=True, asc_shift=None):
        self.ch = Chart(signs, lons, asc, retro)
        self.signs, self.lons, self.asc, self.asc_lon = signs, lons, asc, asc_lon
        self.dashas = list(dashas or [])
        self.birth = birth.replace(tzinfo=None) if birth and birth.tzinfo else birth
        self.now = (now or datetime.now()).replace(tzinfo=None)
        self.kind = kind or "groom"
        self.mangal = mangal
        self.yogas = list(yogas or [])
        self.houses = houses or kh.houses(signs, lons, asc, asc_lon)
        self.moon_nak, self.gana, self.panchang = moon_nak, gana, birth_panchang or {}
        self.age = ((self.now - self.birth).days / 365.25) if self.birth else None
        self.profile = profile or {}       # optional marital status / children / occupation: branch and wording only
        self.windows = {}                  # topic -> {"branch", "raw", "kept"} for report_metrics
        self.gate = gate                   # False: every question and window shown (report_metrics' gate-off run)
        self.asc_shift = asc_shift         # Lagna movement (deg) for -5 / +5 minutes of birth time, for confidence
        self._judgements = {}
        from collections import Counter
        self._best_use = Counter()         # sub-period -> how many topics have it as their best window

    # --- basic facts
    def lord(self, h):
        return self.ch.lord(h)

    def house_of(self, p):
        return self.ch.house(p)

    def sign_of_house(self, h):
        return (self.asc + h - 1) % 12

    def occupants(self, h):
        return [p for p in NINE if p in self.signs and self.house_of(p) == h]

    def aspecting(self, h):
        """Planets (of the seven) casting a full aspect on house h from another sign."""
        target = self.sign_of_house(h)
        out = []
        for p in SEVEN:
            n = _count(self.signs[p], target)
            if self.signs[p] != target and (n == 7 or n in SPECIAL_ASPECTS.get(p, ())):
                out.append(p)
        return out

    def touches(self, p, h):
        """p occupies, aspects or rules house h."""
        return self.house_of(p) == h or p in self.aspecting(h) or self.lord(h) == p

    def strength(self, p):
        """(score, label) of a planet's dignity: strong 2, good 1, average/mixed 0, weak -1."""
        if p not in SEVEN:
            return 0, "average"
        label = planet_strength(self.ch, p)[0]          # the judgement layer's scale (final release fix 1)
        return {"strong": 2, "good": 1, "average": 0, "weakened": -1, "weak": -1}[label], label

    def hscore(self, h):
        return self.houses[h - 1]["score"] if self.houses else 0

    def hverdict(self, h):
        return self.houses[h - 1]["verdict"] if self.houses else "mixed"

    def yoga(self, *keys):
        return [y for y in self.yogas if y["key"] in keys and y.get("strength") != "cancelled"]

    def strength_note(self, p, lang):
        return planet_strength(self.ch, p)[1][0 if lang == "en" else 1] if p in SEVEN else _pl(p, lang)

    # --- timing
    def periods(self, primary, secondary=(), min_age=None, limit=2, horizon=25, topic=None, house=None, avoid=(),
                after=None, by_age=None):
        """The coming Antardashas that carry the topic, best first: at most ``limit`` (never more than 2: the best
        sub-period and one backup). Eligibility is unchanged from phase 2 (``primary`` house lords 2 points,
        ``secondary`` occupants and karakas 1 point; a period needs 2 points with the Antardasha lord taking part).
        Sub-periods are NOT merged into multi-year spans any more (final review 2): each window is one Antardasha,
        ranked by how much its own lord carries the topic, then the two lords together, then a start within the
        next 12 years, then the Antardasha lord touching the topic's main ``house``, then (a tie-break only) how
        many other topics already have that sub-period as their best window, then the lord's strength (weakest
        first for health, whose windows are "extra care"), then the earlier start.

        With ``topic`` the life-stage gate (core/interpret/stages.py) keeps only windows that fit the native's age
        and profile branch; the ungated choice is kept in ``self.windows[topic]["raw"]`` so report_metrics can
        check that no relevant window was dropped.

        Readability rules (owner review, 1 Dec 2026), ahead of everything else in the ranking: a window that has
        less than MIN_WINDOW_MONTHS left (a short sub-period, or one that is nearly over) yields to a longer one;
        then a window listed in ``avoid`` (a related topic's best window: marriage's for children, the career
        step's for a job change) or starting before ``after`` (children before the marriage window, while the
        reading is still "if not yet married") yields to any other qualifying window, and is not moved back to
        first place for being nearer. With ``by_age`` a window starting after that age yields to one starting
        before it (a first marriage: the usual age band before a sub-period 15 years away). They only reorder: if
        every window is short, avoided or late, the best of them is still printed."""
        from ..interpret.judge import strength_value
        limit = min(limit, 2)
        prim, sec = set(primary), set(secondary) - set(primary)
        pts = lambda p: 2 if p in prim else 1 if p in sec else 0
        end_horizon = self.now + timedelta(days=365.25 * horizon)
        soon = self.now + timedelta(days=365.25 * 12)
        house = house or TIMING_HOUSE.get(topic)
        cands = []
        for block in self.dashas:
            md = block.get("mahadasha") or {}
            for ad in block.get("antardashas") or []:
                s, e = ad.get("start_date"), ad.get("end_date")
                if not s or not e or e < self.now or s > end_horizon:
                    continue
                score = pts(md.get("planet")) + pts(ad.get("planet"))
                # the Antardasha lord must carry the topic itself: a Mahadasha lord alone would make the whole
                # Mahadasha (up to 20 years) one 'period', which says nothing
                if score < 2 or not pts(ad.get("planet")):
                    continue
                p = ad.get("planet")
                link = 1 if house and p in SEVEN + ("Rahu", "Ketu") and (self.house_of(p) == house or
                                                                         p in self.aspecting(house)) else 0
                st = strength_value(self, p) if p in SEVEN else 0.0
                if (e - max(s, self.now)).days < 30.44 * MIN_PRINT_MONTHS:
                    continue           # owner review 1 Dec 2026: two months left of a sub-period is not advice
                cands.append({"md": md.get("planet"), "ads": [p], "start": max(s, self.now), "end": e,
                              "score": score, "pts_ad": pts(p), "link": link, "strength": st,
                              "key": (md.get("planet"), p, s.date().isoformat())})

        use = self._best_use

        avoid_keys = {w["key"] if isinstance(w, dict) else w for w in avoid or ()}

        def rank(w):
            st = -w["strength"] if topic == "health" else w["strength"]
            shared = use[w["key"]] if topic != "health" else 0
            short = 1 if (w["end"] - w["start"]).days < 30.44 * MIN_WINDOW_MONTHS else 0
            repeat, early = held_back(w)
            late = 1 if by_age and self.birth and (w["start"] - self.birth).days / 365.25 > by_age else 0
            key = [short]
            if avoid_keys or after:        # a related topic's window yields even to a less strongly carried one
                key += [repeat, early]
            if by_age:
                key.append(late)
            return tuple(key) + (-w["pts_ad"], -w["score"], 0 if w["start"] <= soon else 1, -w["link"], shared, -st,
                                 w["start"])

        def held_back(w):
            return (1 if w["key"] in avoid_keys else 0), (1 if after and w["start"] < after else 0)

        def select(found):
            """The best two by rank, then the nearer one first unless the later one is clearly stronger (its own
            lord, or the two lords together, score higher): then it stays first, marked "later_stronger"."""
            top = [dict(w) for w in sorted(found, key=rank)[:limit]]
            if (len(top) == 2 and top[1]["start"] < top[0]["start"] and
                    (any(held_back(top[1])) or (top[1]["end"] - top[1]["start"]).days < 30.44 * MIN_WINDOW_MONTHS)):
                top = top[:1]          # a nearer window ranked second only for a readability rule is not offered
            if len(top) == 2 and top[1]["start"] < top[0]["start"]:
                a, b = top
                if (a["pts_ad"], a["score"]) > (b["pts_ad"], b["score"]):
                    a["later_stronger"] = True
                else:
                    top = [b, a]
            return top

        floor = self.birth + timedelta(days=365.25 * min_age) if (min_age and self.birth) else None
        raw = select([dict(w, start=max(w["start"], floor)) if floor else w for w in cands
                      if not floor or w["end"] >= floor])
        if not topic:
            return raw
        from ..interpret import stages
        br = self.branch(topic)
        kept = select(stages.gate(topic, br, cands, self.birth)) if self.gate else raw
        self.windows[topic] = {"branch": br, "raw": raw, "kept": kept}
        if kept and topic != "health":
            use[kept[0]["key"]] += 1
        return kept

    def branch(self, topic):
        from ..interpret import stages
        if not self.gate:     # review A5: only the AGE rules are switched off; profile facts still apply
            return stages.branch(topic, 25, self.profile)
        return stages.branch(topic, self.age, self.profile)

    def judge(self, topic):
        """The judgement layer's verdict for a topic (core/interpret/judge.py), computed once."""
        if topic not in self._judgements:
            from ..interpret.judge import judge
            self._judgements[topic] = judge(self, topic)
        return self._judgements[topic]

    def job_vs_business(self):
        if "job_vs_business" not in self._judgements:
            from ..interpret.reconcile import job_vs_business
            jb = job_vs_business(self.judge("employment"), self.judge("business"))
            if self.branch("career") == "legacy":      # at this stage it is a look back over the working life
                jb = dict(jb, text=("Looking at your working life as a whole, " + jb["text"][0][:1].lower() +
                                    jb["text"][0][1:].replace("both paths are open:", "both paths are open;"),
                                    "पूरे कार्य-जीवन को देखें तो, " + jb["text"][1]))
            self._judgements["job_vs_business"] = jb
        return self._judgements["job_vs_business"]

    def period_text(self, w, lang):
        ads = _pls(list(dict.fromkeys(w["ads"])), lang)
        if lang == "en":
            return (f"{_when(w['start'], 'en')} - {_when(w['end'], 'en')}: {_pl(w['md'], 'en')} Mahadasha, "
                    f"{ads} Antardasha")
        return (f"{_when(w['start'], 'hi')} - {_when(w['end'], 'hi')}: {_pl(w['md'], 'hi')} महादशा, "
                f"{ads} अन्तर्दशा")

    def double_transit(self, w, house):
        """True when, in some month of the window, Jupiter and Saturn both occupy or aspect the house (from the
        Lagna) or the sign of its lord. A widely used modern timing rule (popularised by K.N. Rao)."""
        targets = {self.sign_of_house(house), self.signs[self.lord(house)]}
        d = w["start"]
        while d <= w["end"]:
            jd = swe.julday(d.year, d.month, d.day, 12.0)
            j = int(swe.calc_ut(jd, swe.JUPITER, swe.FLG_SWIEPH | swe.FLG_SIDEREAL)[0][0] // 30)
            s = int(swe.calc_ut(jd, swe.SATURN, swe.FLG_SWIEPH | swe.FLG_SIDEREAL)[0][0] // 30)
            hit = lambda planet, sign: any(sign == t or _count(sign, t) in ({7} | SPECIAL_ASPECTS[planet])
                                           for t in targets)
            if hit("Jupiter", j) and hit("Saturn", s):
                return d
            d += timedelta(days=30)
        return None


PACE_QUESTION_BELOW_AGE = 35   # from this age an unmarried native is not asked "early, timely or delayed?"
MIN_PRINT_MONTHS = 3       # a window with less than this left is never printed
NEAR_YEARS = 10            # a "when" for work prefers a window starting within this many years
MARRIAGE_USUAL_UNTIL = 34  # a first-marriage window after this age (or 4 years from now) yields to an earlier one
MIN_WINDOW_MONTHS = 6     # a best window shorter than this reads as noise ("Dec 2026 to Feb 2027")


def _prep_swe():
    from .panchang_engine import EPHE_PATH
    swe.set_ephe_path(EPHE_PATH)
    swe.set_sid_mode(swe.SIDM_LAHIRI)


# ----------------------------------------------------------------- one topic
def topic(key, title, summary, qa, why, caveats, basis, timing=None, reference=None):
    return {"key": key, "title": title, "summary": summary, "qa": qa, "timing": timing or [], "why": why,
            "caveats": caveats, "basis": basis, "reference": reference or []}


def _qa(q_en, q_hi, a_en, a_hi):
    return {"q": (q_en, q_hi), "a": (a_en, a_hi)}


def _tag(qa, spec):
    """Phase 4: give each answer a question id, the state the engine decided (yes/no, label, window ...) and the
    facts behind it, so core/interpret/compose.py can write the long paragraph from the same decision.
    ``spec`` maps the English question (or its start) to (qid, state, facts)."""
    for q in qa:
        for start, (qid, state, facts) in spec.items():
            if q["q"][0].startswith(start):
                q.update(qid=qid, state=state, facts=facts or {})
                break
    return qa


def _house_line(r, h):
    """'7th house in Taurus, lord Venus in the 10th; verdict Supportive' as (en, hi)."""
    s, lord = r.sign_of_house(h), r.lord(h)
    v = r.houses[h - 1]["verdict_label"] if r.houses else ("", "")
    return pair(f"{_cap(_hen(h))} in {_sg(s, 'en')}, lord {_pl(lord, 'en')} in the {_hen(r.house_of(lord))}"
                f" ({v[0]})",
                f"{_hhi(h)} {_sg(s, 'hi')} राशि में, स्वामी {_pl(lord, 'hi')} {_hhi(r.house_of(lord))} में ({v[1]})")


def _timing_lines(r, windows, lang_pair=True, note=None):
    out = [pair(r.period_text(w, "en"), r.period_text(w, "hi")) for w in windows]
    if not out:
        out = [pair("No coming dasha period links the main planets of this area strongly; results come through "
                    "steady effort rather than one marked period.",
                    "आने वाली कोई दशा इस क्षेत्र के मुख्य ग्रहों को प्रबलता से नहीं जोड़ती; फल किसी एक विशेष समय के बजाय "
                    "निरन्तर प्रयास से आते हैं।")]
    if note:
        out.append(note)
    return out


TRAD = pair("Commonly taught Parashari rules (house, lord, occupants, aspects, karaka, varga); no single verse.",
            "प्रचलित पाराशरी नियम (भाव, भावेश, स्थित ग्रह, दृष्टि, कारक, वर्ग); कोई एक श्लोक नहीं।")
LEVELS_NOTE = pair("The support level is this report's own summary of several indications, not a classical term.",
                   "अनुकूलता का स्तर कई संकेतों का इस रिपोर्ट का अपना सार है, शास्त्रीय शब्द नहीं।")


# ================================================================= A. Marriage
SPOUSE_SIGN = {  # element of the 7th sign: traditional colour of the partner's nature
    "fire": pair("energetic, direct and self-respecting", "ऊर्जावान, स्पष्टवादी और स्वाभिमानी"),
    "earth": pair("practical, steady and dependable", "व्यावहारिक, स्थिर और भरोसेमंद"),
    "air": pair("communicative, sociable and thoughtful", "बातचीत में कुशल, मिलनसार और विचारशील"),
    "water": pair("caring, emotional and intuitive", "स्नेही, भावुक और अन्तर्ज्ञानी"),
}
SPOUSE_PLANET = {
    "Sun": pair("dignified, with a strong sense of self", "गरिमामय, आत्मसम्मान वाले"),
    "Moon": pair("gentle and sensitive", "कोमल और संवेदनशील"),
    "Mars": pair("active and assertive", "सक्रिय और दृढ़"),
    "Mercury": pair("youthful, clever and talkative", "युवा मन वाले, चतुर और बातूनी"),
    "Jupiter": pair("principled and wise", "सिद्धान्तवादी और समझदार"),
    "Venus": pair("attractive, affectionate and artistic", "आकर्षक, स्नेही और कलाप्रिय"),
    "Saturn": pair("mature and serious, possibly older", "परिपक्व और गम्भीर, सम्भवतः आयु में बड़े"),
    "Rahu": pair("unconventional, possibly from a different background", "अलग सोच वाले, सम्भवतः भिन्न पृष्ठभूमि से"),
    "Ketu": pair("reserved and inward-looking", "संकोची और अन्तर्मुखी"),
}
ELEMENT = ["fire", "earth", "air", "water"] * 3


def _upapada(r):
    """Upapada Lagna: the arudha of the 12th house (count from the 12th to its lord, the same again; if that lands
    in the 12th itself or the 7th from it, take the 10th from there). Jaimini / Parashari arudha method."""
    h12 = r.sign_of_house(12)
    lord_sign = r.signs[LORD[h12]]
    n = _count(h12, lord_sign)
    ul = (lord_sign + n - 1) % 12
    if ul == h12 or ul == (h12 + 6) % 12:
        ul = (ul + 9) % 12
    return ul


# Phase 5: love or arranged, the partner's work, the direction (all tradition; see docs/decisions.md)
SIGN_DIRECTION = {"fire": pair("east", "पूर्व"), "earth": pair("south", "दक्षिण"), "air": pair("west", "पश्चिम"),
                  "water": pair("north", "उत्तर")}
PLANET_DIRECTION = {"Sun": pair("east", "पूर्व"), "Moon": pair("north-west", "उत्तर-पश्चिम"),
                    "Mars": pair("south", "दक्षिण"), "Mercury": pair("north", "उत्तर"),
                    "Jupiter": pair("north-east", "उत्तर-पूर्व"), "Venus": pair("south-east", "दक्षिण-पूर्व"),
                    "Saturn": pair("west", "पश्चिम"), "Rahu": pair("south-west", "दक्षिण-पश्चिम"),
                    "Ketu": pair("north-east", "उत्तर-पूर्व")}


def love_or_arranged(r):
    """(verdict, love points, arranged points, reasons): love when the 5th (romance) and 7th (marriage) are linked,
    Venus meets Mars or the Moon, or Rahu sits in the 5th or 7th; arranged when the 7th lord links with the 2nd
    (family) or 9th (tradition) or Jupiter or Saturn touches the 7th. Commonly taught; no single classical verse."""
    l5, l7 = r.lord(5), r.lord(7)
    love, arr, why = 0, 0, []
    if l5 == l7 or r.ch.link(l5, l7):
        love += 2
        why.append(pair("the rulers of romance (5th) and marriage (7th) are linked", "प्रेम (पंचम) और विवाह (सप्तम) के स्वामी जुड़े हैं"))
    if r.house_of(l5) == 7 or r.house_of(l7) == 5:
        love += 2
        why.append(pair("the ruler of one of the 5th and 7th houses sits in the other", "पंचम और सप्तम में से एक का स्वामी दूसरे में बैठा है"))
    if r.signs["Venus"] in (r.signs["Mars"], r.signs["Moon"]):
        love += 1
        why.append(pair("Venus shares a sign with Mars or the Moon", "शुक्र मंगल या चन्द्र के साथ एक राशि में हैं"))
    if r.house_of("Rahu") in (5, 7):
        love += 1
        why.append(pair("Rahu sits in the 5th or 7th house", "राहु पंचम या सप्तम भाव में हैं"))
    if r.house_of(l7) in (2, 9) or r.house_of(r.lord(2)) == 7 or r.house_of(r.lord(9)) == 7:
        arr += 2
        why.append(pair("the ruler of marriage links with the houses of family and tradition (2nd, 9th)", "विवाह के स्वामी कुटुम्ब और परम्परा के भावों (द्वितीय, नवम) से जुड़े हैं"))
    if "Jupiter" in r.occupants(7) or "Jupiter" in r.aspecting(7):
        arr += 1
        why.append(pair("Jupiter, the planet of tradition, touches the 7th house", "परम्परा के ग्रह गुरु सप्तम भाव को स्पर्श करते हैं"))
    if "Saturn" in r.occupants(7) or "Saturn" in r.aspecting(7):
        arr += 1
        why.append(pair("Saturn touches the 7th house, which favours a considered choice", "शनि सप्तम भाव को स्पर्श करते हैं, जो सोच-समझकर चुनाव के अनुकूल है"))
    verdict = "love" if love >= arr + 2 else "arranged" if arr >= love + 2 else "either"
    return verdict, love, arr, why


def _marriage_extra(r):
    verdict, love, arr, why = love_or_arranged(r)
    t = {"love": pair("a love marriage, or a match you choose yourself, is favoured",
                      "प्रेम विवाह, या स्वयं चुना गया सम्बन्ध, अनुकूल है"),
         "arranged": pair("an arranged marriage, or one your family helps with, is favoured",
                          "परिवार द्वारा तय, या परिवार की सहायता से हुआ विवाह अनुकूल है"),
         "either": pair("both are open: a match you choose that the family also blesses suits you best",
                        "दोनों खुले हैं: स्वयं चुना गया और परिवार द्वारा आशीर्वादित सम्बन्ध सबसे अनुकूल है")}[verdict]
    # the partner's work: the 10th from the 7th is the 4th house
    l4 = r.lord(4)
    work = [p for p in dict.fromkeys(r.occupants(4) + [l4]) if p in CAREER][:2]
    s7 = r.sign_of_house(7)
    d_sign, d_lord = SIGN_DIRECTION[ELEMENT[s7]], PLANET_DIRECTION[r.lord(7)]
    qa = [
        _qa("Love or arranged marriage?", "प्रेम विवाह या परिवार द्वारा तय?",
            _cap(t[0]) + (f" ({_and([w[0] for w in why[:2]], 'en')})." if why else "."),
            t[1] + (f" ({_and([w[1] for w in why[:2]], 'hi')})।" if why else "।")),
        _qa("What might the partner do for a living?", "जीवनसाथी का कार्य क्या हो सकता है?",
            f"Traditionally the 4th house (the 10th from the 7th) points to fields of {_pls(work, 'en')}: "
            f"{CAREER[work[0]][0]}.",
            f"परम्परा में चतुर्थ भाव (सप्तम से दशम) {_pls(work, 'hi')} के क्षेत्रों की ओर संकेत करता है: {CAREER[work[0]][1]}।"),
        _qa("Which direction might the partner come from?", "जीवनसाथी किस दिशा से हो सकते हैं?",
            f"Traditionally the {_sg(s7, 'en')} 7th house points {d_sign[0]}, and its ruler {_pl(r.lord(7), 'en')} "
            f"{d_lord[0]}, from your birthplace.",
            f"परम्परा में {_sg(s7, 'hi')} राशि का सप्तम भाव {d_sign[1]} और उसके स्वामी {_pl(r.lord(7), 'hi')} "
            f"{d_lord[1]} दिशा की ओर संकेत करते हैं, आपके जन्मस्थान से।"),
    ]
    _tag(qa, {
        "Love or arranged": ("marriage.love", verdict, {"why": pair(_and([w[0] for w in why[:2]], "en"),
                                                                   _and([w[1] for w in why[:2]], "hi")) if why else None,
                                                       "love_pts": love, "arr_pts": arr}),
        "What might the partner do": ("marriage.spouse_work", "any", {"planets": pair(_pls(work, "en"), _pls(work, "hi")),
                                                                     "fields": pair(CAREER[work[0]][0], CAREER[work[0]][1])}),
        "Which direction": ("marriage.direction", "any", {"dir_sign": d_sign, "dir_lord": d_lord,
                                                          "sign7": pair(_sg(s7, "en"), _sg(s7, "hi"))}),
    })
    return qa


def exam_years(r, years=9, max_age=35, min_age=18):
    """Years that favour government and competitive exams: the Antardasha lord is the Sun (government), the 10th
    lord (status), the 6th lord (competition) or Jupiter for at least half the year, or for a quarter of it with
    Jupiter transiting a kendra or trikona from the Lagna. Only up to age ``max_age`` (exam age limits)."""
    from datetime import datetime as _dt
    good = {"Sun", r.lord(10), r.lord(6), "Jupiter"}
    out = []
    first = r.now.year if r.now.month < 9 else r.now.year + 1      # a year that is mostly over is not offered
    for y in range(first, first + years):
        if r.birth and (y - r.birth.year) > max_age:
            break
        if r.birth and (y - r.birth.year) < min_age:
            continue
        months = 0
        for m in range(1, 13):
            d = _dt(y, m, 15)
            for block in r.dashas:
                for ad in block.get("antardashas") or []:
                    if ad["start_date"] <= d < ad["end_date"] and ad["planet"] in good:
                        months += 1
        jd = swe.julday(y, 7, 1, 12.0)
        j = int(swe.calc_ut(jd, swe.JUPITER, swe.FLG_SWIEPH | swe.FLG_SIDEREAL)[0][0] // 30)
        jup_ok = _count(r.asc, j) in (1, 4, 5, 7, 9, 10)
        if months >= 6 or (months >= 3 and jup_ok):
            out.append(y)
    return out[:4]


MANGAL_REF = {"Lagna": ("your rising sign", "आपके लग्न"), "Moon": ("your Moon sign", "आपकी चन्द्र राशि"),
              "Venus": ("Venus", "शुक्र")}


def _mangal_from(r, m):
    """(en, hi) 'counted from your Moon sign, Mars falls in the 2nd house ...': where the dosha comes from, so a
    reader sees why it is mentioned when Mars itself sits elsewhere from the rising sign (final review 7)."""
    if not m or not m.get("positions"):
        return None
    en = "; ".join(f"counted from {MANGAL_REF[ref][0]}, Mars is in the {_hen(h)}" for ref, h in m["positions"])
    hi = "; ".join(f"{MANGAL_REF[ref][1]} से गिनने पर मंगल {_hhi(h)} में हैं" for ref, h in m["positions"])
    lagna = r.house_of("Mars")
    if all(ref != "Lagna" for ref, _ in m["positions"]):
        en += f", while from your rising sign it is in your {_hen(lagna)}, which this rule does not count"
        hi += f", जबकि लग्न से वे आपके {_hhi(lagna)} में हैं, जिसे यह नियम नहीं गिनता"
    return pair(en, hi)


def marriage(r):
    lord7 = r.lord(7)
    karakas = ["Venus"] + (["Jupiter"] if r.kind == "bride" else [])
    s7, occ7 = r.sign_of_house(7), [p for p in r.occupants(7)]
    score = r.hscore(7)
    why, delay, early = [], [], []
    why.append(_house_line(r, 7))
    for k in karakas:
        why.append(pair(f"Karaka - {r.strength_note(k, 'en')}", f"कारक - {r.strength_note(k, 'hi')}"))
        score += r.strength(k)[0]
    # delay / early indications (commonly taught)
    if "Saturn" in occ7 or "Saturn" in r.aspecting(7) or r.signs["Saturn"] == r.signs[lord7]:
        delay.append(pair("Saturn touches the 7th house or its lord", "शनि सप्तम भाव या सप्तमेश को प्रभावित करते हैं"))
    if r.house_of(lord7) in DUSTHANA:
        delay.append(pair(f"7th lord {_pl(lord7, 'en')} sits in the {_hen(r.house_of(lord7))}",
                          f"सप्तमेश {_pl(lord7, 'hi')} {_hhi(r.house_of(lord7))} में"))
    if r.strength("Venus")[1] in ("weak", "weakened"):
        delay.append(pair("Venus is not fully strong", "शुक्र पूर्ण बली नहीं"))
    if any(p in GENTLE for p in occ7) or "Jupiter" in r.aspecting(7):
        early.append(pair("a gentle planet or Jupiter's aspect supports the 7th house",
                          "सौम्य ग्रह या गुरु की दृष्टि सप्तम भाव को सहारा देती है"))
    if r.house_of(lord7) in KENDRA | TRIKONA and r.strength(lord7)[0] >= 1:
        early.append(pair("the 7th lord is well placed and strong", "सप्तमेश शुभ स्थान में और बली है"))
    pace = ("delayed" if len(delay) >= 2 and len(delay) > len(early) else
            "early" if len(early) >= 2 and not delay else "timely")
    pace_t = {"delayed": pair("later than average, after some patience", "औसत से कुछ देर से, धैर्य के बाद"),
              "early": pair("at a comfortable, possibly early age", "सहज, सम्भवतः कम आयु में"),
              "timely": pair("at the usual age", "सामान्य आयु में")}[pace]
    # timing: lords of 7 and 2 (family), Venus, occupants of 7; from age 20
    mbr = r.branch("marriage")
    first_time = mbr.startswith("first_marriage") or mbr == "arranging"
    by_age = (max(MARRIAGE_USUAL_UNTIL, (r.age or 0) + 4) if first_time else
              (r.age or 0) + 5 if mbr == "engaged" else (r.age or 0) + NEAR_YEARS)   # owner review 1 Dec 2026
    windows = r.periods([lord7, r.lord(2)], karakas + occ7, min_age=20, topic="marriage", by_age=by_age)
    dt_note = None
    if windows:
        for w in windows:
            w["dt"] = r.double_transit(w, 7)
        best = next((w for w in windows if w.get("dt")), windows[0])
        if best.get("dt"):
            dt_note = pair(f"Jupiter and Saturn both touch your 7th house or its lord around {_when(best['dt'], 'en')} "
                           f"(the 'double transit'), which strengthens the period {_when(best['start'], 'en')} - "
                           f"{_when(best['end'], 'en')}.",
                           f"लगभग {_when(best['dt'], 'hi')} में गुरु और शनि दोनों आपके सप्तम भाव या सप्तमेश को स्पर्श करते हैं "
                           f"('दोहरा गोचर'), जिससे {_when(best['start'], 'hi')} - {_when(best['end'], 'hi')} की अवधि और "
                           f"प्रबल होती है।")
    # spouse nature
    nat_en = [SPOUSE_SIGN[ELEMENT[s7]][0]] + [SPOUSE_PLANET[p][0] for p in occ7]
    nat_hi = [SPOUSE_SIGN[ELEMENT[s7]][1]] + [SPOUSE_PLANET[p][1] for p in occ7]
    # harmony and strain
    harmony = []
    if "Jupiter" in r.aspecting(7) or "Jupiter" in occ7:
        harmony.append(pair("Jupiter's influence on the 7th house", "सप्तम भाव पर गुरु का प्रभाव"))
    v = r.houses[6]["varga"][0] if r.houses else ""
    d9_ok = "confirms" in v
    if d9_ok:
        harmony.append(pair("the Navamsha (D9) confirming the 7th house", "नवमांश (D9) द्वारा सप्तम भाव की पुष्टि"))
    strain = [p for p in occ7 if p in ("Mars", "Saturn", "Rahu", "Ketu", "Sun")]
    ul = _upapada(r)
    ul2 = (ul + 1) % 12
    ul2_occ = [p for p in NINE if r.signs.get(p) == ul2]
    ul_harsh = [p for p in ul2_occ if p in HARSH]
    ul_line = pair(f"Upapada Lagna (the house of marriage by arudha) is {_sg(ul, 'en')}; the 2nd from it "
                   f"({_sg(ul2, 'en')}) holds {_pls(ul2_occ, 'en') or 'no planet'}",
                   f"उपपद लग्न (आरूढ़ से विवाह का भाव) {_sg(ul, 'hi')} है; उससे दूसरी राशि ({_sg(ul2, 'hi')}) में "
                   f"{_pls(ul2_occ, 'hi') or 'कोई ग्रह नहीं'}")
    why.append(ul_line)
    if r.houses:
        why.append(pair(r.houses[6]["varga"][0], r.houses[6]["varga"][1]))
    lvl, words = r.judge("marriage")["label"], r.judge("marriage")["words"]   # judgement layer
    m = r.mangal
    mangal_line = (pair("Mangal Dosha: not present.", "मंगल दोष: नहीं है।") if not m or not m.get("present") else
                   pair("Mangal Dosha: present but cancelled by a parihara rule.", "मंगल दोष: है, पर परिहार से भंग।")
                   if m.get("cancelled") else
                   pair("Mangal Dosha: present in a reduced form.", "मंगल दोष: न्यून रूप में है।")
                   if m.get("severity") == "low" else
                   pair("Mangal Dosha: present; match it with the partner's chart in Kundali Milan.",
                        "मंगल दोष: है; कुण्डली मिलान में जीवनसाथी की कुण्डली से मिलाएँ।"))
    first = windows[0] if windows else None
    br = r.branch("marriage")
    first_like = br.startswith("first_marriage")
    coming = first_like or br in ("arranging", "engaged")        # a first marriage still ahead
    ages = None
    if first and r.birth:
        ages = (int((first["start"] - r.birth).days / 365.25), int((first["end"] - r.birth).days / 365.25))
    age_en = f" (about age {_age_span(*ages)})" if ages and coming and r.age < 40 else ""
    age_hi = f" (लगभग {_age_span(*ages)} वर्ष की आयु)" if ages and coming and r.age < 40 else ""
    pt_en = (r.period_text(first, "en") + age_en) if first else ""
    pt_hi = (r.period_text(first, "hi") + age_hi) if first else ""
    none_en = "No coming dasha period links these planets strongly; it depends more on your own choices and effort."
    none_hi = "कोई आने वाली दशा इन ग्रहों को प्रबलता से नहीं जोड़ती; यह आपके चुनाव और प्रयास पर अधिक निर्भर है।"
    # The question asked depends on the branch (core/interpret/stages.py); a blank profile keeps the wording
    # conditional, so no status is assumed from age.
    when = {
        "first_marriage": (("When is marriage likely?", "विवाह कब सम्भावित है?"),
                           (f"The period that best supports marriage is {pt_en}.",
                            f"विवाह के लिए सबसे अनुकूल अवधि {pt_hi} है।")),
        "first_marriage_single": (("When is marriage likely?", "विवाह कब सम्भावित है?"),
                                  (f"The period that best supports marriage is {pt_en}.",
                                   f"विवाह के लिए सबसे अनुकूल अवधि {pt_hi} है।")),
        "first_marriage_if": (("When is marriage likely?", "विवाह कब सम्भावित है?"),
                              (f"If you are not yet married, the period that best supports marriage is {pt_en}. If "
                               f"you are married, read it as a time that strengthens the marriage.",
                               f"यदि अभी विवाह नहीं हुआ है, तो विवाह के लिए सबसे अनुकूल अवधि {pt_hi} है। यदि विवाह हो "
                               f"चुका है, तो इसे दाम्पत्य को सुदृढ़ करने वाला समय समझें।")),
        "harmony": (("When is married life most supported?", "दाम्पत्य जीवन को सबसे अधिक सहारा कब मिलता है?"),
                    (f"Periods that strengthen married life and understanding with your partner: {pt_en}.",
                     f"दाम्पत्य जीवन और जीवनसाथी से समझ को सुदृढ़ करने वाली अवधि: {pt_hi}।")),
        "harmony_if": (("Which periods support marriage or partnership?", "विवाह या साझेदारी के लिए सहायक अवधि?"),
                       (f"If you are married, {pt_en} strengthens married life; if you are not, the same period "
                        f"supports a partnership.",
                        f"यदि आप विवाहित हैं, तो {pt_hi} दाम्पत्य जीवन को सुदृढ़ करती है; यदि नहीं, तो यही अवधि साझेदारी "
                        f"के लिए अनुकूल है।")),
        "family_harmony": (("When are family harmony and companionship best supported?",
                            "पारिवारिक सामंजस्य और साथ को सबसे अधिक सहारा कब मिलता है?"),
                           (f"The period that most favours family harmony and companionship is {pt_en}.",
                            f"पारिवारिक सामंजस्य और साथ के लिए सबसे अनुकूल अवधि {pt_hi} है।")),
        "companionship": (("Is there support for companionship or a new marriage?",
                           "क्या साथी या नए विवाह के योग हैं?"),
                          (f"The chart supports a caring companionship, or a new marriage if you wish it, especially "
                           f"in {pt_en}. Take your time; the right decision is the one you feel at peace with.",
                           f"कुण्डली एक स्नेहपूर्ण साथ, या आप चाहें तो नए विवाह के अनुकूल है, विशेषकर {pt_hi} में। "
                           f"समय लें; सही निर्णय वही है जिससे आपको शान्ति मिले।")),
        # owner review 1 Dec 2026: the match being looked for, an engagement, a separation
        "arranging": (("When is the match and the wedding best supported?",
                       "रिश्ता तय होने और विवाह के लिए अनुकूल समय कब है?"),
                      (f"The period that best supports finding the right match and the wedding is {pt_en}.",
                       f"सही रिश्ता मिलने और विवाह के लिए सबसे अनुकूल अवधि {pt_hi} है।")),
        "engaged": (("Which period supports the first years of married life?",
                     "दाम्पत्य जीवन के पहले वर्षों के लिए कौन-सी अवधि सहायक है?"),
                    (f"The period that most supports married life in its early years is {pt_en}. The wedding date "
                     f"itself is best fixed with a muhurat.",
                     f"दाम्पत्य जीवन के शुरुआती वर्षों के लिए सबसे सहायक अवधि {pt_hi} है। विवाह की तिथि मुहूर्त से तय "
                     f"करना उत्तम है।")),
        "separated": (("Which periods support healing or a settled decision?",
                       "सुलह या स्पष्ट निर्णय के लिए कौन-सी अवधि सहायक है?"),
                      (f"The period {pt_en} supports calm talks and a settled decision, whether that is coming back "
                       f"together or moving on in peace.",
                       f"{pt_hi} की अवधि शान्त बातचीत और स्पष्ट निर्णय के अनुकूल है, चाहे वह फिर साथ आना हो या शान्ति "
                       f"से आगे बढ़ना।")),
    }[br]
    when_a = when[1] if first else (none_en, none_hi)
    qa = [_qa(when[0][0], when[0][1], when_a[0] + (" " + dt_note[0] if dt_note else ""),
              when_a[1] + (" " + dt_note[1] if dt_note else ""))]
    if first_like and (r.age is None or r.age < PACE_QUESTION_BELOW_AGE):   # "early or at the usual age?" is moot later
        cond_en = "If you are not yet married: " if br == "first_marriage_if" else ""
        cond_hi = "यदि अभी विवाह नहीं हुआ है: " if br == "first_marriage_if" else ""
        qa.append(_qa("Early, timely or delayed?", "जल्दी, समय पर या देर से?",
                      f"{cond_en}the chart leans to marriage {pace_t[0]}."[:1].upper() +
                      f"{cond_en}the chart leans to marriage {pace_t[0]}."[1:] +
                      (f" Reasons for delay: {_and([d[0] for d in delay], 'en')}." if delay else ""),
                      f"{cond_hi}कुण्डली {pace_t[1]} विवाह की ओर झुकती है।" +
                      (f" विलम्ब के कारण: {_and([d[1] for d in delay], 'hi')}।" if delay else "")))
    life_q = (("What does the chart say about a future partnership?", "भावी साझेदारी के बारे में क्या संकेत हैं?")
              if br == "companionship" else
              ("What does the chart say about the marriage?", "विवाह के बारे में कुण्डली क्या कहती है?")
              if br == "separated" else
              ("What does the chart say about the coming marriage?", "आने वाले विवाह के बारे में क्या संकेत हैं?")
              if br in ("arranging", "engaged") else
              ("What does the chart say about companionship and family harmony?",
               "साथ और पारिवारिक सामंजस्य के बारे में क्या संकेत हैं?") if br == "family_harmony" else
              ("What does the chart say about married life?", "दाम्पत्य जीवन के बारे में क्या संकेत हैं?"))
    qa += [
        _qa(life_q[0], life_q[1],
            f"The 7th house shows {words[0]}." + (f" Harmony is helped by {_and([h[0] for h in harmony], 'en')}."
                                                  if harmony else ""),
            f"सप्तम भाव में {words[1]} है।" + (f" सामंजस्य में सहायक: {_and([h[1] for h in harmony], 'hi')}।"
                                              if harmony else "")),
        _qa("What is the partner's nature, traditionally?", "परम्परा के अनुसार जीवनसाथी का स्वभाव?",
            f"Traditionally the 7th house in {_sg(s7, 'en')} describes a partner who is {'; '.join(nat_en)}.",
            f"परम्परा में {_sg(s7, 'hi')} राशि का सप्तम भाव ऐसे जीवनसाथी का संकेत देता है जो {'; '.join(nat_hi)} हों।"),
        _qa("Are there obstacles or strain?", "क्या बाधा या तनाव के संकेत हैं?",
            (f"{_pls(strain, 'en')} in the 7th house can bring friction at times; patience, clear talk and shared "
             f"goals help." if strain else "No harsh planet sits in the 7th house.")
            + (f" Harsh planets next to the Upapada ({_pls(ul_harsh, 'en')}) call for extra care and patience in a "
               f"marriage; they are not a prediction of separation." if ul_harsh else ""),
            (f"सप्तम भाव में {_pls(strain, 'hi')} कभी-कभी टकराव ला सकते हैं; धैर्य, स्पष्ट बातचीत और साझा लक्ष्य "
             f"सहायक हैं।" if strain else "सप्तम भाव में कोई क्रूर ग्रह नहीं है।")
            + (f" उपपद से दूसरे स्थान में क्रूर ग्रह ({_pls(ul_harsh, 'hi')}) विवाह में अधिक धैर्य और सावधानी माँगते हैं; "
               f"यह अलगाव का फलकथन नहीं है।" if ul_harsh else "")),
    ]
    if br not in ("family_harmony", "separated"):   # matching is for a marriage to come; not at 60+ or in a separation
        qa.append(_qa("Mangal Dosha and matching", "मंगल दोष और मिलान", mangal_line[0] + " For a partner's chart, use "
                      "Kundali Milan on this site.", mangal_line[1] + " जीवनसाथी की कुण्डली के लिए इस साइट का कुण्डली मिलान देखें।"))
    best_dt = next((w["dt"] for w in windows if w.get("dt")), None)
    if first_like or br in ("companionship", "arranging"):   # phase 5: three questions people ask before marrying
        extra = _marriage_extra(r)
        if br == "arranging":                                # the family is already arranging it
            extra = [q for q in extra if not q["q"][0].startswith("Love or arranged")]
        qa += extra
    _tag(qa, {
        when[0][0]: ("marriage.when", "window" if first else "none", {"dt": best_dt}),
        "Early, timely": ("marriage.pace", pace, {"delay": pair(_and([d[0] for d in delay], "en"),
                                                                _and([d[1] for d in delay], "hi")) if delay else None,
                                                      "early": pair(_and([d[0] for d in early], "en"),
                                                                    _and([d[1] for d in early], "hi")) if early else None}),
        life_q[0]: ("marriage.life", lvl, {"harmony": pair(_and([h[0] for h in harmony], "en"),
                                                          _and([h[1] for h in harmony], "hi")) if harmony else None}),
        "What is the partner": ("marriage.partner", "any", {"sign": pair(_sg(s7, "en"), _sg(s7, "hi")),
                                                             "nature": pair("; ".join(nat_en), "; ".join(nat_hi))}),
        "Are there obstacles": ("marriage.strain", "both" if strain and ul_harsh else "strain" if strain else
                                "upapada" if ul_harsh else "none",
                                {"strain": pair(_pls(strain, "en"), _pls(strain, "hi")) if strain else None,
                                 "ul": pair(_pls(ul_harsh, "en"), _pls(ul_harsh, "hi")) if ul_harsh else None}),
        "Mangal Dosha": ("marriage.mangal", "none" if not m or not m.get("present") else "cancelled"
                         if m.get("cancelled") else "low" if m.get("severity") == "low" else "present",
                         {"mangal_from": _mangal_from(r, m)}),
    })
    span_en = f"{_when(first['start'], 'en')} - {_when(first['end'], 'en')}" if first else ""
    span_hi = f"{_when(first['start'], 'hi')} - {_when(first['end'], 'hi')}" if first else ""
    summary = {
        "first_marriage": pair(f"Marriage: {words[0]}; the chart leans to marriage {pace_t[0]}." +
                               (f" Best supportive period: {span_en}." if first else ""),
                               f"विवाह: {words[1]}; विवाह {pace_t[1]} होने का झुकाव।" +
                               (f" सबसे सहायक अवधि: {span_hi}।" if first else "")),
        "first_marriage_single": pair(f"Marriage: {words[0]}." + (f" Best supportive period: {span_en}." if first else ""),
                                      f"विवाह: {words[1]}।" + (f" सबसे सहायक अवधि: {span_hi}।" if first else "")),
        "first_marriage_if": pair(f"Marriage: {words[0]}." + (f" If not yet married, the best supportive period is "
                                                              f"{span_en}." if first else ""),
                                  f"विवाह: {words[1]}।" + (f" यदि अभी विवाह नहीं हुआ है, तो सबसे सहायक अवधि {span_hi} है।"
                                                         if first else "")),
        "harmony": pair(f"Married life: {words[0]}." + (f" A supportive period: {span_en}." if first else ""),
                        f"दाम्पत्य जीवन: {words[1]}।" + (f" सहायक अवधि: {span_hi}।" if first else "")),
        "harmony_if": pair(f"Marriage and partnership: {words[0]}." + (f" A supportive period: {span_en}." if first
                                                                        else ""),
                           f"विवाह और साझेदारी: {words[1]}।" + (f" सहायक अवधि: {span_hi}।" if first else "")),
        "family_harmony": pair(f"Family harmony and companionship: {words[0]}." + (f" A supportive period: {span_en}."
                                                                                   if first else ""),
                               f"पारिवारिक सामंजस्य और साथ: {words[1]}।" + (f" सहायक अवधि: {span_hi}।" if first else "")),
        "companionship": pair(f"Companionship and partnership: {words[0]}." + (f" A supportive period: {span_en}."
                                                                                if first else ""),
                              f"साथ और साझेदारी: {words[1]}।" + (f" सहायक अवधि: {span_hi}।" if first else "")),
        "arranging": pair(f"Marriage: {words[0]}." + (f" Best period for the match and the wedding: {span_en}." if first
                                                      else ""),
                          f"विवाह: {words[1]}।" + (f" रिश्ते और विवाह के लिए सबसे अनुकूल अवधि: {span_hi}।" if first else "")),
        "engaged": pair(f"Marriage: {words[0]}." + (f" A supportive period for the early years: {span_en}." if first
                                                    else ""),
                        f"विवाह: {words[1]}।" + (f" शुरुआती वर्षों के लिए सहायक अवधि: {span_hi}।" if first else "")),
        "separated": pair(f"Marriage: {words[0]}." + (f" A period for calm talks and a settled decision: {span_en}."
                                                      if first else ""),
                          f"विवाह: {words[1]}।" + (f" शान्त बातचीत और स्पष्ट निर्णय की अवधि: {span_hi}।" if first else "")),
    }[br]
    caveats = [pair("A probable period is when the planets support it; the actual date depends on your own "
                    "decisions and circumstances.",
                    "सम्भावित अवधि वह समय है जब ग्रह अनुकूल होते हैं; वास्तविक तिथि आपके निर्णय और परिस्थितियों पर "
                    "निर्भर है।")]
    if br in ("companionship", "separated"):
        caveats.append(pair("This reading looks ahead only; it does not judge the past or anyone in it.",
                            "यह पठन केवल आगे देखता है; यह अतीत या उसमें किसी व्यक्ति का मूल्यांकन नहीं करता।"))
    basis = [TRAD, pair("Timing: Vimshottari dasha of the 7th and 2nd lords and Venus; the Jupiter-Saturn 'double "
                        "transit' is a modern timing rule (K.N. Rao), not a classical verse.",
                        "समय: सप्तमेश, द्वितीयेश और शुक्र की विंशोत्तरी दशा; गुरु-शनि 'दोहरा गोचर' आधुनिक नियम है "
                        "(के.एन. राव), शास्त्रीय श्लोक नहीं।"),
             pair("Upapada: Jaimini / Parashari arudha method.", "उपपद: जैमिनी / पाराशरी आरूढ़ पद्धति।"), LEVELS_NOTE]
    return topic("marriage", pair("Marriage and relationships", "विवाह एवं दाम्पत्य जीवन"), summary, qa, why, caveats,
                 "tradition", _timing_lines(r, windows, note=dt_note), basis)


# ================================================================= B. Career
CAREER = {
    "Sun": pair("government, administration, management, medicine, politics",
                "सरकारी सेवा, प्रशासन, प्रबन्धन, चिकित्सा, राजनीति"),
    "Moon": pair("public dealing, hospitality, nursing, food, travel, water-related work",
                 "जन सम्पर्क, आतिथ्य, नर्सिंग, खाद्य, यात्रा, जल से जुड़े कार्य"),
    "Mars": pair("engineering, police and defence, sports, surgery, land and construction",
                 "इंजीनियरिंग, पुलिस और रक्षा, खेल, शल्य चिकित्सा, भूमि और निर्माण"),
    "Mercury": pair("commerce, accounts, writing, teaching, IT, communication, trade",
                    "वाणिज्य, लेखा, लेखन, अध्यापन, आईटी, संचार, व्यापार"),
    "Jupiter": pair("teaching, law, finance and banking, advisory work, religion",
                    "अध्यापन, कानून, वित्त और बैंकिंग, परामर्श, धर्म"),
    "Venus": pair("arts, media, fashion, design, luxury goods, hospitality",
                  "कला, मीडिया, फैशन, डिज़ाइन, विलासिता की वस्तुएँ, आतिथ्य"),
    "Saturn": pair("industry, manufacturing, mining, oil, labour, large organisations, service",
                   "उद्योग, विनिर्माण, खनन, तेल, श्रम, बड़े संगठन, सेवा"),
    "Rahu": pair("technology, foreign companies, research, unconventional fields",
                 "तकनीक, विदेशी कम्पनियाँ, शोध, अपरम्परागत क्षेत्र"),
    "Ketu": pair("research, coding, healing, spiritual work", "शोध, कोडिंग, उपचार, आध्यात्मिक कार्य"),
}


def _career_extra(r, br, l10, occ10):
    from ..interpret import stages
    raw = r.periods([l10, r.lord(6)], occ10 + ["Saturn", "Mercury"], house=10, horizon=12,
                    avoid=(r.windows.get("career") or {}).get("kept") or ())   # a job change 25 years away is not advice
    jobs = stages.gate("career", br, raw, r.birth) if r.gate else raw        # best first, at most two
    out = []
    span = lambda w, lang: f"{_when(w['start'], lang)} - {_when(w['end'], lang)}"
    no_employer = br in ("own_business", "farming", "homemaker", "exam_prep", "first_job")
    out.append(_qa("When might a job change or a new job come?", "नौकरी में बदलाव या नई नौकरी कब?",
                   ("Periods that support a new job or a change: " + "; ".join(span(w, "en") for w in jobs) + ".")
                   if jobs else "No coming period links the planets of work strongly; change when you are ready.",
                   ("नई नौकरी या बदलाव के लिए सहायक अवधियाँ: " + "; ".join(span(w, "hi") for w in jobs) + "।")
                   if jobs else "कोई आने वाली अवधि काम के ग्रहों को प्रबलता से नहीं जोड़ती; तैयार होने पर बदलाव करें।"))
    step = ((r.windows.get("career") or {}).get("kept") or [None])[0]
    same = bool(jobs and step and jobs[0]["key"] == step["key"])    # no other period: say so, don't repeat it blindly
    out[-1].update(qid="career.jobs", state="same" if same else "window" if jobs else "none", facts={"windows": jobs})
    if no_employer:                   # owner review 1 Dec 2026: no "job change" for business, farm, home, exam prep
        out.pop()
    occ = (r.profile or {}).get("occupation")
    young = r.age is not None and occ != "government_job" and (                 # already in government service
        r.age <= 33 or (r.age < 45 and occ in ("student", "looking", "exam_prep")))   # exam age limits
    if young:
        ys = exam_years(r)
        ytxt = pair(_and([str(y) for y in ys], "en"), _and([str(y) for y in ys], "hi"))
        out.append(_qa("Which years favour government exams?", "सरकारी परीक्षाओं के लिए कौन-से वर्ष अनुकूल?",
                       f"The years that most support government and competitive exams: {ytxt[0]}." if ys else
                       "No year in the coming period stands out; steady preparation counts most.",
                       f"सरकारी और प्रतियोगी परीक्षाओं के लिए सबसे सहायक वर्ष: {ytxt[1]}।" if ys else
                       "आने वाले समय में कोई वर्ष विशेष नहीं; निरन्तर तैयारी सबसे महत्वपूर्ण है।"))
        out[-1].update(qid="career.exams", state="yes" if ys else "none", facts={"years": ytxt if ys else None})
    return out


def career(r):
    from . import varga
    l10 = r.lord(10)
    occ10 = r.occupants(10)
    # Brihat Jataka ch. 10 (Karmajiva): the lord of the navamsha sign held by the 10th lord shows the source of work
    nav_sign = varga.varga_sign(r.lons[l10], 9)
    source = LORD[nav_sign]
    fields = list(dict.fromkeys([source] + [p for p in occ10 if p in CAREER] + [l10]))[:3]
    # government vs private: a defined combination (tradition-specific, no single classical rule)
    gov, pvt, gov_why, pvt_why = 0, 0, [], []
    for p in ("Sun", "Moon"):
        if r.touches(p, 10) or r.signs[l10] in OWN[p]:
            gov += 1 + (1 if r.strength(p)[0] >= 1 else 0)
            gov_why.append(pair(f"{_pl(p, 'en')} is linked with the 10th house", f"{_pl(p, 'hi')} दशम भाव से जुड़े हैं"))
    if r.touches("Jupiter", 10):
        gov += 1
        gov_why.append(pair("Jupiter is linked with the 10th house", "गुरु दशम भाव से जुड़े हैं"))
    if r.strength("Sun")[0] >= 1 and r.house_of("Sun") in KENDRA:
        gov += 1
        gov_why.append(pair("a strong Sun in a kendra", "केन्द्र में बली सूर्य"))
    if r.houses and "Dashamsha" in r.houses[9]["varga"][0] and "Sun" in (l10, source):
        gov += 1
    for p in ("Mercury", "Saturn", "Rahu", "Venus"):
        if r.house_of(p) == 10 or l10 == p:
            pvt += 1
            pvt_why.append(pair(f"{_pl(p, 'en')} rules or sits in the 10th house", f"{_pl(p, 'hi')} दशमेश या दशम में"))
    sector = ("government" if gov >= pvt + 2 else "private" if pvt >= gov + 1 else "either")
    sector_t = {"government": pair("leans to government or public-sector work", "सरकारी या सार्वजनिक क्षेत्र की ओर झुकाव"),
                "private": pair("leans to private-sector or independent work", "निजी क्षेत्र या स्वतन्त्र कार्य की ओर झुकाव"),
                "either": pair("does not lean clearly either way; both are open", "किसी एक ओर स्पष्ट झुकाव नहीं; दोनों खुले हैं")}[sector]
    # job vs independent: 6th (service) against 7th + 3rd (trade, initiative) and Mercury
    job = r.hscore(6) + r.strength(r.lord(6))[0]
    own = (r.hscore(7) + r.hscore(3)) / 2 + r.strength("Mercury")[0]
    mode = pair("employment (a job) suits better than running your own work", "स्वतन्त्र कार्य से अधिक नौकरी अनुकूल") \
        if job > own + 1 else pair("independent work or business suits as well as or better than a job",
                                   "नौकरी जितना या उससे अधिक स्वतन्त्र कार्य/व्यापार अनुकूल") if own > job + 1 else \
        pair("both a job and independent work are open; the dashas decide which phase favours which",
             "नौकरी और स्वतन्त्र कार्य दोनों खुले हैं; कौन-सा चरण किसके अनुकूल है, यह दशाएँ तय करती हैं")
    movable = r.sign_of_house(10) % 3 == 0
    change = [p for p in occ10 if p in ("Rahu", "Ketu")] + (["movable"] if movable else [])
    leader = r.yoga("raj", "dharma_karma", "yogakaraka", "neecha_bhanga", "ruchaka", "shasha", "hamsa", "malavya",
                    "bhadra", "amala")
    abroad = r.touches(r.lord(12), 10) or r.house_of(l10) in (9, 12) or r.house_of("Rahu") in (10, 12)
    score = r.hscore(10) + r.strength(l10)[0]
    lvl, words = r.judge("career")["label"], r.judge("career")["words"]   # judgement layer
    cbr = r.branch("career")
    near = (None if cbr == "legacy" or r.age is None else
            max(26, r.age + 6) if cbr == "first_job" else r.age + NEAR_YEARS)   # owner review 1 Dec 2026
    if cbr == "exam_prep":      # selection: the same planets as the exam years (exam_years)
        windows = r.periods([l10, r.lord(6)], occ10 + ["Sun", "Jupiter"], topic="career", by_age=near)
    else:
        windows = r.periods([l10, r.lord(11)], occ10 + ["Sun", "Mercury", "Jupiter", "Saturn"], topic="career",
                            by_age=near)   # karakas of the 10th
    qa = [
        _qa("Which career fields suit me?", "कौन-से करियर क्षेत्र उपयुक्त हैं?",
            f"Fields of {_and([_pl(p, 'en') for p in fields], 'en')}: " + "; ".join(CAREER[p][0] for p in fields if p in CAREER) + ".",
            f"{_and([_pl(p, 'hi') for p in fields], 'hi')} के क्षेत्र: " + "; ".join(CAREER[p][1] for p in fields if p in CAREER) + "।"),
        _qa("Government or private job?", "सरकारी या निजी नौकरी?",
            f"The chart {sector_t[0]} (government indications {gov}, private {pvt}).",
            f"कुण्डली में {sector_t[1]} (सरकारी संकेत {gov}, निजी {pvt})।"),
        _qa("Job or independent work?", "नौकरी या स्वतन्त्र कार्य?", *r.job_vs_business()["text"]),
        _qa("Is the career stable? Are changes indicated?", "क्या करियर स्थिर है? बदलाव के संकेत?",
            ("Changes of role or field are likely at times (" + _and([("a movable sign on the 10th house" if c == "movable"
              else f"{_pl(c, 'en')} in the 10th") for c in change], "en") + "); they can be steps up." if change else
             "The 10th house shows a steady course; changes come mainly with the dasha periods below."),
            ("कभी-कभी भूमिका या क्षेत्र में बदलाव सम्भव (" + _and([("दशम में चर राशि" if c == "movable" else
              f"दशम में {_pl(c, 'hi')}") for c in change], "hi") + "); ये उन्नति के कदम भी हो सकते हैं।" if change else
             "दशम भाव स्थिर मार्ग दिखाता है; बदलाव मुख्यतः नीचे की दशाओं में आते हैं।")),
        _qa("Promotion, leadership, authority?", "पदोन्नति, नेतृत्व, अधिकार?",
            (f"Yes, the chart has {_and([y['name'][0] for y in leader[:3]], 'en')}, which raise the chance of rising "
             f"to responsibility." if leader else "No Raj Yoga is formed; growth comes through steady work and skill.")
            ,
            (f"हाँ, कुण्डली में {_and([y['name'][1] for y in leader[:3]], 'hi')} हैं, जो उत्तरदायित्व तक पहुँचने की "
             f"सम्भावना बढ़ाते हैं।" if leader else "कोई राज योग नहीं बनता; उन्नति निरन्तर कार्य और कौशल से आती है।")),
        _qa("Work abroad?", "विदेश में काम?",
            "There are links between the 10th house and the 12th or 9th house / Rahu, which raise the chance of work "
            "abroad or with foreign companies." if abroad else "No strong link for work abroad; work is more likely "
            "in your own country.",
            "दशम भाव का द्वादश या नवम भाव / राहु से सम्बन्ध है, जो विदेश या विदेशी कम्पनियों में काम की सम्भावना बढ़ाता "
            "है।" if abroad else "विदेश में काम का प्रबल सम्बन्ध नहीं; काम अपने देश में अधिक सम्भावित है।"),
    ]
    br = r.branch("career")
    first = windows[0] if windows else None
    ages = (int((first["start"] - r.birth).days / 365.25), int((first["end"] - r.birth).days / 365.25))         if first and r.birth else None
    pt_en = (r.period_text(first, "en") + (f" (about age {_age_span(*ages)})" if ages and r.age < 40 else ""))         if first else ""
    pt_hi = (r.period_text(first, "hi") + (f" (लगभग {_age_span(*ages)} वर्ष की आयु)" if ages and r.age < 40 else ""))         if first else ""
    none = pair("No coming dasha period links the career planets strongly; steady effort counts most.",
                "कोई आने वाली दशा करियर के ग्रहों को प्रबलता से नहीं जोड़ती; निरन्तर प्रयास सबसे महत्वपूर्ण है।")
    if br == "legacy":
        drop = ("Government or private job?", "Job or independent work?", "Is the career stable? Are changes indicated?",
                "Promotion, leadership, authority?")
        qa = [q for q in qa if q["q"][0] not in drop]
        qa.insert(1, _qa("Recognition and legacy?", "सम्मान और विरासत?",
                         (f"The chart has {_and([y['name'][0] for y in leader[:3]], 'en')}, which raise the chance of "
                          f"recognition for your life's work; mentoring and sharing experience are well supported."
                          if leader else "Recognition comes from the work you have built; mentoring and sharing "
                          "experience suit this stage."),
                         (f"कुण्डली में {_and([y['name'][1] for y in leader[:3]], 'hi')} हैं, जो आपके जीवन-कार्य के सम्मान "
                          f"की सम्भावना बढ़ाते हैं; मार्गदर्शन और अनुभव बाँटना अनुकूल है।" if leader else
                          "सम्मान आपके किए गए कार्य से आता है; मार्गदर्शन और अनुभव बाँटना इस चरण के अनुकूल है।")))
        qa.insert(2, _qa("Which periods favour recognition or new projects?", "सम्मान या नए कार्यों के लिए अनुकूल अवधि?",
                         *(pair(f"{pt_en}.", f"{pt_hi}।") if first else none)))
    else:
        drop = {"own_business": ("Government or private job?", "Job or independent work?"),
                "farming": ("Government or private job?", "Job or independent work?", "Which career fields suit me?",
                            "Promotion, leadership, authority?"),
                "homemaker": ("Government or private job?", "Promotion, leadership, authority?"),
                "exam_prep": ("Promotion, leadership, authority?",)}.get(br, ())
        qa = [q for q in qa if q["q"][0] not in drop]
        when = {"first_job": (("When might the first job come?", "पहली नौकरी कब मिल सकती है?"),
                              pair(f"The period that best supports starting work is {pt_en}.",
                                   f"काम शुरू करने के लिए सबसे सहायक अवधि {pt_hi} है।")),
                "job_search": (("When is finding work most supported?", "काम मिलने के लिए सबसे अनुकूल समय कब?"),
                               pair(f"The period that most supports finding work is {pt_en}; apply widely then.",
                                    f"काम मिलने के लिए सबसे सहायक अवधि {pt_hi} है; उस समय व्यापक रूप से आवेदन करें।")),
                "job": (("When is the next career step supported?", "करियर का अगला कदम कब अनुकूल है?"),
                        pair(f"The period that best supports a career step is {pt_en}.",
                             f"करियर के अगले कदम के लिए सहायक अवधि {pt_hi} है।")),
                # owner review 1 Dec 2026: the work the customer actually does
                "exam_prep": (("When is selection in a government exam or job most supported?",
                               "सरकारी परीक्षा या नौकरी में चयन के लिए सबसे अनुकूल समय कब है?"),
                              pair(f"The period that best supports selection is {pt_en}; plan your main attempts "
                                   f"around it.", f"चयन के लिए सबसे सहायक अवधि {pt_hi} है; अपने मुख्य प्रयास उसी के "
                                   f"आसपास रखें।")),
                "own_business": (("When is the next step in your work or business supported?",
                                  "आपके काम या व्यवसाय के अगले कदम के लिए अनुकूल समय कब है?"),
                                 pair(f"The period that best supports growing your work or business is {pt_en}.",
                                      f"आपके काम या व्यवसाय को बढ़ाने के लिए सबसे सहायक अवधि {pt_hi} है।")),
                "farming": (("Which periods support your farm work and income?",
                             "खेती और उससे आय के लिए कौन-सी अवधि सहायक है?"),
                            pair(f"The period that best supports your farm work and the income from it is {pt_en}.",
                                 f"खेती और उससे होने वाली आय के लिए सबसे सहायक अवधि {pt_hi} है।")),
                "homemaker": (("When is a new skill or your own work best supported?",
                               "नया कौशल या अपना काम शुरू करने के लिए अनुकूल समय कब है?"),
                              pair(f"The period that best supports learning a new skill, starting your own work or "
                                   f"returning to work is {pt_en}.",
                                   f"नया कौशल सीखने, अपना काम शुरू करने या फिर से काम पर लौटने के लिए सबसे सहायक "
                                   f"अवधि {pt_hi} है।"))}[br]
        qa.insert(1, _qa(when[0][0], when[0][1], *(when[1] if first else none)))
    if br != "legacy":                                        # phase 5: job timing and exam years
        qa += _career_extra(r, br, l10, occ10)
    if (r.profile or {}).get("residence") == "abroad":       # already abroad: "work abroad?" is not a question
        qa = [q for q in qa if q["q"][0] != "Work abroad?"]
    yn = lambda b: "yes" if b else "no"
    leader_names = pair(_and([y['name'][0] for y in leader[:3]], 'en'), _and([y['name'][1] for y in leader[:3]], 'hi'))
    lead1 = {"yoga1": leader[0]["name"] if leader else None, "n_more": max(0, len(leader) - 1)}
    _tag(qa, {
        "Which career fields": ("career.fields", "any", {"planets": pair(_pls(fields, "en"), _pls(fields, "hi")),
                                                        "fields": pair(CAREER[fields[0]][0], CAREER[fields[0]][1])}),
        "When might the first job": ("career.when", "window" if first else "none", {}),
        "When is finding work": ("career.when", "window" if first else "none", {}),
        "When is the next career step": ("career.when", "window" if first else "none", {}),
        "When is selection in a government": ("career.when", "window" if first else "none", {}),
        "When is the next step in your work": ("career.when", "window" if first else "none", {}),
        "Which periods support your farm": ("career.when", "window" if first else "none", {}),
        "When is a new skill": ("career.when", "window" if first else "none", {}),
        "Which periods favour recognition": ("career.legacy_when", "window" if first else "none", {}),
        "Recognition and legacy": ("career.legacy", yn(leader), {"yogas": leader_names, **lead1}),
        "Government or private": ("career.sector", sector, {}),
        "Job or independent": ("career.mode", r.job_vs_business()["verdict"], {}),
        "Is the career stable": ("career.stable", "change" if change else "steady", {}),
        "Promotion, leadership": ("career.promo", yn(leader), {"yogas": leader_names, **lead1}),
        "Work abroad": ("career.abroad", yn(abroad), {}),
    })
    why = [_house_line(r, 10),
           pair(f"10th lord {_pl(l10, 'en')} is in {_sg(nav_sign, 'en')} in the Navamsha, ruled by {_pl(source, 'en')}: "
                f"the source of work (Brihat Jataka ch. 10, Karmajiva)",
                f"दशमेश {_pl(l10, 'hi')} नवमांश में {_sg(nav_sign, 'hi')} में, जिसके स्वामी {_pl(source, 'hi')}: आजीविका "
                f"का स्रोत (बृहज्जातक अ. 10, कर्माजीव)")]
    why += gov_why + pvt_why
    if r.houses:
        why.append(pair(r.houses[9]["varga"][0], r.houses[9]["varga"][1]))
    summary = (pair(f"Work and legacy: {words[0]}; strengths in the fields of {_pls(fields[:2], 'en')}.",
                    f"कार्य और विरासत: {words[1]}; {_pls(fields[:2], 'hi')} के क्षेत्रों में शक्ति।") if br == "legacy" else
               pair(f"Work: {words[0]}.", f"कार्य: {words[1]}।") if br in ("farming",) else
               pair(f"Work: {words[0]}; suited fields of {_pls(fields[:2], 'en')}.",
                    f"कार्य: {words[1]}; {_pls(fields[:2], 'hi')} के क्षेत्र अनुकूल।") if br in ("own_business", "homemaker") else
               pair(f"Career: {words[0]}; suited fields of {_pls(fields[:2], 'en')}; {sector_t[0]}.",
                    f"करियर: {words[1]}; {_pls(fields[:2], 'hi')} के क्षेत्र अनुकूल; {sector_t[1]}।"))
    caveats = [pair("Fields are traditional significations; your training and interest decide the actual job.",
                    "क्षेत्र पारम्परिक कारकत्व हैं; वास्तविक नौकरी आपकी शिक्षा और रुचि तय करती है।"),
               pair("The government/private lean is a weighing of several indications; no single classical rule "
                    "decides it.", "सरकारी/निजी झुकाव कई संकेतों का आकलन है; कोई एक शास्त्रीय नियम इसे तय नहीं करता।")]
    basis = [pair("Source of work: Brihat Jataka ch. 10 (Karmajiva).", "आजीविका का स्रोत: बृहज्जातक अ. 10 (कर्माजीव)।"),
             TRAD, LEVELS_NOTE]
    return topic("career", pair("Career, profession and employment", "करियर एवं नौकरी"), summary, qa, why, caveats,
                 "classical", _timing_lines(r, windows), basis)


# ================================================================= C. Business
def business(r):
    aptitude = r.hscore(7) + r.hscore(3) + r.strength("Mercury")[0] + (1 if r.touches("Mercury", 10) else 0)
    success = r.hscore(11) + r.hscore(2) + len(r.yoga("dhana", "lakshmi")) * 2
    partner = r.hscore(7) + r.strength(r.lord(7))[0]
    apt_w = r.judge("business")["words"]
    _, suc_w = level(success)
    _, par_w = level(partner)
    fields = [p for p in dict.fromkeys([r.lord(7), r.lord(10)] + r.occupants(7) + r.occupants(10)) if p in CAREER][:3]
    loss = [h for h in (2, 11) if r.lord(h) and r.house_of(r.lord(h)) in (8, 12)]
    windows = r.periods([r.lord(7), r.lord(10), r.lord(11)], ["Mercury"] + r.occupants(7) + r.occupants(11), topic="business",
                        by_age=(r.age + NEAR_YEARS + 2) if r.age is not None and r.age < 70 else None)
    qa = [
        _qa("Is business suitable, or is a job better?", "व्यापार उपयुक्त है या नौकरी बेहतर?",
            f"Business aptitude shows {apt_w[0]}; chances of business gains show {suc_w[0]}. "
            + r.job_vs_business()["text"][0],
            f"व्यापारिक योग्यता में {apt_w[1]}; व्यापार से लाभ में {suc_w[1]}। " + r.job_vs_business()["text"][1]),
        _qa("Which kinds of business?", "किस प्रकार का व्यापार?",
            _cap("; ".join(CAREER[p][0] for p in fields)) + ".", "; ".join(CAREER[p][1] for p in fields) + "।"),
        _qa("Is partnership favourable?", "क्या साझेदारी अनुकूल है?",
            f"Partnership (7th house) shows {par_w[0]}." + (" Keep agreements in writing." if partner < 1 else ""),
            f"साझेदारी (सप्तम भाव) में {par_w[1]}।" + (" समझौते लिखित में रखें।" if partner < 1 else "")),
        _qa("Are losses or instability indicated?", "क्या हानि या अस्थिरता के संकेत हैं?",
            (f"The lord of the {_and([_hen(h) for h in loss], 'en')} sits in a house of expense or change, so keep "
             f"reserves and avoid over-borrowing." if loss else "No marked sign of business losses; ordinary care "
             "with money is enough."),
            (f"{_and([_hhi(h) for h in loss], 'hi')} का स्वामी व्यय या परिवर्तन के भाव में है, अतः बचत रखें और अधिक ऋण "
             f"से बचें।" if loss else "व्यापारिक हानि का विशेष संकेत नहीं; धन में सामान्य सावधानी पर्याप्त है।")),
        _qa("When is it good to start or expand?", "आरम्भ या विस्तार का अच्छा समय?",
            ("Periods that support it: " + "; ".join(r.period_text(w, "en") for w in windows) + ".") if windows else
            "No coming period links the business planets strongly; start when you are ready and the plan is sound.",
            ("सहायक अवधियाँ: " + "; ".join(r.period_text(w, "hi") for w in windows) + "।") if windows else
            "कोई आने वाली अवधि व्यापार के ग्रहों को प्रबलता से नहीं जोड़ती; तैयारी और योजना पक्की होने पर आरम्भ करें।"),
    ]
    if r.branch("business") == "owner":        # owner review 1 Dec 2026: they already run one
        for q in qa:
            if q["q"][0].startswith("Is business suitable"):
                q["q"] = ("How well does business suit you?", "व्यवसाय आपके लिए कितना उपयुक्त है?")
            elif q["q"][0].startswith("When is it good to start"):
                q["q"] = ("When is it good to expand your business?", "व्यवसाय बढ़ाने का अच्छा समय कब है?")
    if r.branch("business") == "manage":
        qa = [q for q in qa if not q["q"][0].startswith(("Is business suitable", "When is it good to start"))]
        qa.append(_qa("When is it best to consolidate or hand over what you have built?",
                      "जो बनाया है उसे सँभालने या सौंपने का अच्छा समय कब है?",
                      ("Periods that support managing, consolidating or handing over your work: " +
                       "; ".join(r.period_text(w, "en") for w in windows) + ".") if windows else
                      "No coming period stands out; review what you own with family and advisers when it suits you.",
                      ("अपने कार्य को सँभालने, समेटने या सौंपने के लिए सहायक अवधियाँ: " +
                       "; ".join(r.period_text(w, "hi") for w in windows) + "।") if windows else
                      "कोई आने वाली अवधि विशेष नहीं; सुविधा अनुसार परिवार और सलाहकारों के साथ अपनी सम्पत्ति की समीक्षा करें।"))
    _tag(qa, {
        "When is it best to consolidate": ("business.when", "window" if windows else "none", {}),
        "Is business suitable": ("business.suit", r.job_vs_business()["verdict"], {}),
        "How well does business": ("business.suit", r.job_vs_business()["verdict"], {}),
        "When is it good to expand": ("business.when", "window" if windows else "none", {}),
        "Which kinds of business": ("business.kinds", "any", {"fields": pair(CAREER[fields[0]][0], CAREER[fields[0]][1])
                                                              if fields else pair("trade", "व्यापार")}),
        "Is partnership": ("business.partner", level(partner)[0], {}),
        "Are losses": ("business.loss", "yes" if loss else "no",
                       {"houses": pair(_and([_hen(h) for h in loss], "en"), _and([_hhi(h) for h in loss], "hi"))}),
        "When is it good to start": ("business.when", "window" if windows else "none", {}),
    })
    why = [_house_line(r, 7), _house_line(r, 3), _house_line(r, 11), _house_line(r, 2),
           pair(r.strength_note('Mercury', 'en'), r.strength_note('Mercury', 'hi'))]
    summary = pair(f"Business - aptitude: {apt_w[0]}; gains: {suc_w[0]}; partnership: {par_w[0]}.",
                   f"व्यापार - योग्यता: {apt_w[1]}; लाभ: {suc_w[1]}; साझेदारी: {par_w[1]}।")
    caveats = [pair("A favourable chart does not replace a sound plan, capital and market research.",
                    "अनुकूल कुण्डली ठोस योजना, पूँजी और बाज़ार की जानकारी का स्थान नहीं लेती।")]
    return topic("business", pair("Business and entrepreneurship", "व्यापार एवं व्यवसाय"), summary, qa, why, caveats,
                 "tradition", _timing_lines(r, windows), [TRAD, LEVELS_NOTE])


# ================================================================= D. Wealth
def wealth(r):
    score = sum(r.hscore(h) for h in (2, 11)) + (r.hscore(5) + r.hscore(9) + r.hscore(10)) / 3
    dhana = r.yoga("dhana", "lakshmi")
    score += 2 * len(dhana)
    lvl, words = r.judge("wealth")["label"], r.judge("wealth")["words"]   # judgement layer
    occ11 = r.occupants(11)
    many = len([p for p in occ11 if p != "Ketu"]) >= 2 or r.sign_of_house(11) % 3 == 2
    sudden = r.touches(r.lord(8), 11) or "Rahu" in occ11 or r.house_of(r.lord(11)) == 8
    spend = r.house_of(r.lord(2)) == 12 or r.house_of(r.lord(11)) == 12 or r.hscore(12) <= -2
    windows = r.periods([r.lord(2), r.lord(11)], ["Jupiter"] + occ11 + r.occupants(2), topic="wealth",
                        by_age=(r.age + NEAR_YEARS) if r.age is not None else None)
    qa = [
        _qa("Will wealth accumulate?", "क्या धन संचय होगा?",
            f"Savings and income show {words[0]}." + (f" The chart has {_and([y['name'][0] for y in dhana], 'en')}, "
                                                      f"which raises the chance of building wealth." if dhana else ""),
            f"बचत और आय में {words[1]}।" + (f" कुण्डली में {_and([y['name'][1] for y in dhana], 'hi')} है, जो धन "
                                          f"संचय की सम्भावना बढ़ाता है।" if dhana else "")),
        _qa("When do your finances improve most?", "आर्थिक स्थिति सबसे अधिक कब सुधरती है?",
            *(pair(f"Finances improve most in {r.period_text(windows[0], 'en')}.",
                   f"आर्थिक स्थिति सबसे अधिक {r.period_text(windows[0], 'hi')} में सुधरती है।") if windows else
              pair("No coming period stands out for money; steady saving matters most.",
                   "धन के लिए कोई आने वाली अवधि विशेष नहीं; निरन्तर बचत सबसे महत्वपूर्ण है।"))),
        _qa("Regular income?", "नियमित आय?", f"The 11th house (income) shows {level(r.hscore(11))[1][0]}.",
            f"एकादश भाव (आय) में {level(r.hscore(11))[1][1]}।"),
        _qa("Several sources of income?", "आय के कई स्रोत?",
            "Yes, more than one source of income is indicated." if many else "Income is more likely from one main "
            "source.", "हाँ, एक से अधिक आय स्रोत के संकेत हैं।" if many else "आय मुख्यतः एक स्रोत से सम्भावित है।"),
        _qa("Sudden gains?", "अचानक लाभ?",
            "The 8th or Rahu links with the 11th house, which raises the chance of sudden or unexpected gains; treat "
            "them as a bonus, not a plan." if sudden else "No strong sign of sudden gains; wealth comes through "
            "steady work.", "अष्टम या राहु का एकादश से सम्बन्ध अचानक लाभ की सम्भावना बढ़ाता है; इन्हें योजना नहीं, "
            "अतिरिक्त मानें।" if sudden else "अचानक लाभ का प्रबल संकेत नहीं; धन निरन्तर कार्य से आता है।"),
        _qa("Expenses and instability?", "व्यय और अस्थिरता?",
            "Spending can run high (the 2nd or 11th lord is in the 12th, or the 12th house is stressed); a budget "
            "and savings habit help." if spend else "No marked sign of heavy expenses.",
            "व्यय अधिक हो सकता है (द्वितीयेश या एकादशेश द्वादश में, या द्वादश भाव पीड़ित); बजट और बचत की आदत सहायक।"
            if spend else "भारी व्यय का विशेष संकेत नहीं।"),
    ]
    _tag(qa, {
        "Will wealth": ("wealth.accum", lvl, {"dhana": pair(_and([y['name'][0] for y in dhana], 'en'),
                                                          _and([y['name'][1] for y in dhana], 'hi')) if dhana else None}),
        "Regular income": ("wealth.income", level(r.hscore(11))[0], {}),
        "When do your finances": ("wealth.when", "window" if windows else "none", {}),
        "Several sources": ("wealth.sources", "yes" if many else "no", {}),
        "Sudden gains": ("wealth.sudden", "yes" if sudden else "no", {}),
        "Expenses and": ("wealth.spend", "yes" if spend else "no", {}),
    })
    why = [_house_line(r, 2), _house_line(r, 11), _house_line(r, 5), _house_line(r, 9)]
    if r.houses:
        why.append(pair(r.houses[1]["varga"][0], r.houses[1]["varga"][1]))
    summary = pair(f"Wealth: {words[0]}" + (f"; {dhana[0]['name'][0]} present" if dhana else "") + ".",
                   f"धन: {words[1]}" + (f"; {dhana[0]['name'][1]} उपस्थित" if dhana else "") + "।")
    caveats = [pair("No chart guarantees money; these are tendencies that savings and good decisions turn into results.",
                    "कोई कुण्डली धन की गारंटी नहीं देती; ये प्रवृत्तियाँ हैं जिन्हें बचत और सही निर्णय फल में बदलते हैं।")]
    return topic("wealth", pair("Wealth, income and financial stability", "धन एवं आर्थिक स्थिति"), summary, qa, why,
                 caveats, "tradition", _timing_lines(r, windows), [TRAD, LEVELS_NOTE])


# ================================================================= E. Rivals
def rivals(r):
    l6 = r.lord(6)
    occ6 = r.occupants(6)
    win = (sum(1 for p in occ6 if p in HARSH) + (1 if r.house_of(l6) in DUSTHANA else 0) +
           (1 if r.strength("Mars")[0] >= 1 else 0) + (1 if r.strength("Saturn")[0] >= 1 else 0) +
           len(r.yoga("harsha")) * 2)
    strong_opp = r.house_of(l6) in KENDRA and r.strength(l6)[0] >= 1 and win < 2
    exams = win + (r.hscore(5) > 0) + (r.strength("Mercury")[0] >= 1)
    dispute = r.house_of(l6) in (7, 12) or ("Rahu" in occ6 and r.hscore(6) < 0)
    work = r.house_of(l6) == 10 or l6 == r.lord(10)
    windows = r.periods([l6], occ6 + ["Mars"], limit=2, topic="rivals")
    qa = [
        _qa("Can I overcome competitors?", "क्या प्रतिस्पर्धियों पर विजय मिलेगी?",
            "Yes, the chart gives a good capacity to overcome rivals and obstacles." if win >= 2 else
            "Rivals can be handled with preparation; avoid needless confrontations.",
            "हाँ, कुण्डली शत्रु और बाधाओं पर विजय की अच्छी क्षमता देती है।" if win >= 2 else
            "तैयारी से प्रतिस्पर्धियों से निपटा जा सकता है; अनावश्यक टकराव से बचें।"),
        _qa("Strong opposition?", "प्रबल विरोध?",
            "Opponents can be capable; stay well prepared and keep your work documented." if strong_opp else
            "No sign of unusually strong opposition.",
            "विरोधी सक्षम हो सकते हैं; पूरी तैयारी रखें और अपना कार्य लिखित रखें।" if strong_opp else
            "असामान्य रूप से प्रबल विरोध का संकेत नहीं।"),
        _qa("Competitive examinations?", "प्रतियोगी परीक्षाएँ?",
            "Support for success in competitive exams is good." if exams >= 3 else
            "Success comes with steady, well-planned preparation.",
            "प्रतियोगी परीक्षाओं में सफलता का अच्छी अनुकूलता है।" if exams >= 3 else
            "सफलता निरन्तर और योजनाबद्ध तैयारी से आती है।"),
        _qa("Disputes or litigation?", "विवाद या मुकदमे?",
            "There is some tendency to disputes; settling matters by agreement usually works better than a long "
            "fight. This is not a prediction of legal trouble." if dispute else "No marked tendency to disputes.",
            "विवाद की कुछ प्रवृत्ति है; लम्बे संघर्ष के बजाय समझौते से मामले सुलझाना प्रायः बेहतर रहता है। यह कानूनी "
            "समस्या का फलकथन नहीं है।" if dispute else "विवाद की विशेष प्रवृत्ति नहीं।"),
        _qa("Workplace conflicts?", "कार्यस्थल पर टकराव?",
            "The 6th lord is linked with the 10th house: friction with colleagues can arise; clear roles help."
            if work else "No special sign of workplace conflict.",
            "षष्ठेश का दशम से सम्बन्ध: सहकर्मियों से कभी-कभी टकराव; स्पष्ट भूमिकाएँ सहायक।" if work else
            "कार्यस्थल पर टकराव का विशेष संकेत नहीं।"),
    ]
    if r.branch("rivals") == "no_exams":
        qa = [q for q in qa if not q["q"][0].startswith("Competitive examinations")]
    case = _case_answers(r, win)                 # owner review 1 Dec 2026: someone facing a dispute now
    if case:
        qa = case + qa
    _tag(qa, {
        "Can I overcome": ("rivals.overcome", "yes" if win >= 2 else "no", {}),
        "Strong opposition": ("rivals.opposition", "yes" if strong_opp else "no", {}),
        "Competitive examinations": ("rivals.exams", "yes" if exams >= 3 else "no", {}),
        "Disputes or": ("rivals.disputes", "yes" if dispute else "no", {}),
        "Workplace conflicts": ("rivals.workplace", "yes" if work else "no", {}),
    })
    why = [_house_line(r, 6), pair(r.strength_note('Mars', 'en'), r.strength_note('Mars', 'hi')),
           pair(r.strength_note('Saturn', 'en'), r.strength_note('Saturn', 'hi'))]
    summary = pair("Rivals and obstacles: " + ("good capacity to overcome them." if win >= 2 else
                                               "manageable with preparation."),
                   "शत्रु और बाधाएँ: " + ("विजय की अच्छी क्षमता।" if win >= 2 else "तैयारी से नियन्त्रण योग्य।"))
    caveats = [pair("Ordinary competition is not the same as serious disputes; nothing here predicts danger.",
                    "सामान्य प्रतिस्पर्धा गम्भीर विवाद नहीं है; यहाँ कुछ भी खतरे का फलकथन नहीं है।")]
    if case:
        caveats.append(CASE_CAVEAT)
    return topic("rivals", pair("Rivals, competition and disputes", "शत्रु, प्रतियोगिता एवं विवाद"), summary, qa, why,
                 caveats, "tradition", _timing_lines(r, windows, note=pair(
                     "These are periods when competition is more active; with preparation they also bring wins.",
                     "इन अवधियों में प्रतिस्पर्धा अधिक सक्रिय रहती है; तैयारी से इनमें विजय भी मिलती है।")),
                 [TRAD, LEVELS_NOTE])


# ---- a dispute the customer is facing now (owner review 1 Dec 2026). Never a prediction of a court's decision.
CASE_HOUSES = {"property": (4, 8), "family": (7, 2), "money": (2, 11), "job": (10, 6), "other": (6,)}
CASE_KIND = {"property": pair("property, land or inheritance", "सम्पत्ति, ज़मीन या विरासत"),
             "family": pair("family or marriage", "परिवार या विवाह"),
             "money": pair("money or business", "धन या व्यापार"),
             "job": pair("work or government", "नौकरी या सरकारी"),
             "other": pair("", "")}
CASE_CAVEAT = pair("Nothing here predicts what a court will decide. The chart shows when effort is better supported; "
                   "the case itself is decided by facts, papers and your lawyer's advice.",
                   "यहाँ कुछ भी न्यायालय के निर्णय का फलकथन नहीं है। कुण्डली बताती है कि कब प्रयास को अधिक सहारा है; मुकदमा "
                   "तथ्यों, कागज़ों और आपके वकील की सलाह से तय होता है।")


def _case_answers(r, win):
    """Three answers for a customer who ticked "court cases and disputes" (Kundali.dispute_type): when the matter
    is better supported, settle or pursue, and what the chart says about the area the dispute is about.
    Victory over opponents is read, as commonly taught, from the lords of the 11th (gains, success) and the 1st (the
    self), the 3rd (courage) and Mars, and harsh planets in the upachaya houses; the 7th house is the other party
    and agreements; the dispute's own area is the house it is about (CASE_HOUSES)."""
    kind = (r.profile or {}).get("dispute_type")
    if not kind:
        return []
    from ..interpret.judge import LABEL_WORDS
    harsh_up = [p for p in NINE if p in HARSH and r.house_of(p) in (3, 6, 11)]
    windows = r.periods([r.lord(11), r.lord(1)], ["Mars", r.lord(3)] + harsh_up, horizon=10,
                        by_age=(r.age + 6) if r.age is not None else None)
    first = windows[0] if windows else None
    agree = r.hscore(7)
    settle = ("both" if win >= 2 and agree > 0 else "fight" if win >= 2 else "settle" if agree > 0 else "careful")
    houses = CASE_HOUSES.get(kind, (6,))
    score = sum(r.hscore(h) for h in houses) / len(houses)
    label = "strong" if score >= 2 else "good" if score >= 1 else "mixed" if score > -1 else "care"
    noun = CASE_KIND.get(kind, CASE_KIND["other"])
    area = pair(f"this {noun[0]} dispute" if noun[0] else "this dispute",
                f"यह {noun[1]} विवाद" if noun[1] else "यह विवाद")
    close = bool((r.profile or {}).get("dispute_close"))     # the customer asked when it will end
    when_q = (("When can the dispute be brought to a close?", "विवाद का निपटारा कब हो सकता है?") if close else
              ("When is the dispute most likely to turn in your favour?", "विवाद कब आपके पक्ष में जाने की अधिक सम्भावना है?"))
    if close:
        when_a = (pair(f"The period most supportive for bringing the matter to a close, through a settlement, a "
                       f"compromise or a decision, is {r.period_text(first, 'en')}.",
                       f"समझौते, सुलह या निर्णय से मामले को समाप्ति तक लाने के लिए सबसे सहायक अवधि "
                       f"{r.period_text(first, 'hi')} है।") if first else
                  pair("No coming period stands out for closing the matter, so it is likely to move at the court's "
                       "own pace.", "मामले के निपटारे के लिए कोई आने वाली अवधि विशेष नहीं, अतः यह न्यायालय की अपनी गति से "
                       "चलने की सम्भावना है।"))
    else:
        when_a = (pair(f"The period that best supports a favourable turn is {r.period_text(first, 'en')}.",
                       f"अनुकूल मोड़ के लिए सबसे सहायक अवधि {r.period_text(first, 'hi')} है।") if first else
                  pair("No coming period stands out, so steady preparation matters more than timing.",
                       "कोई आने वाली अवधि विशेष नहीं, अतः समय से अधिक निरन्तर तैयारी महत्वपूर्ण है।"))
    qa = [
        _qa(*when_q, *when_a),
        _qa("Settle or fight on?", "समझौता करें या लड़ाई जारी रखें?",
            *{"fight": pair("The chart gives you strength against opponents, so pursuing the matter with good "
                            "preparation is supported.", "कुण्डली विरोधियों पर बल देती है, अतः अच्छी तैयारी से मामला आगे "
                            "बढ़ाना अनुकूल है।"),
              "settle": pair("Agreements are better supported than a long fight, so a fair settlement is the "
                             "stronger road.", "लम्बे संघर्ष से अधिक समझौते को सहारा है, अतः उचित समझौता बेहतर मार्ग है।"),
              "both": pair("You are in a position of strength, which also makes a fair settlement possible on good "
                           "terms.", "आप शक्ति की स्थिति में हैं, जिससे अच्छी शर्तों पर उचित समझौता भी सम्भव है।"),
              "careful": pair("Neither a fight nor an agreement is strongly supported, so keep the matter small and "
                              "try mediation through elders first.", "न संघर्ष और न समझौता प्रबल रूप से समर्थित है, अतः "
                              "मामले को छोटा रखें और पहले बड़ों के माध्यम से मध्यस्थता का प्रयास करें।")}[settle]),
        _qa("What does the chart say about this dispute?", "इस विवाद के बारे में कुण्डली क्या कहती है?",
            f"The area of {area[0]} shows {LABEL_WORDS[label][0]}.", f"{area[1]} के क्षेत्र में "
                                                                     f"{LABEL_WORDS[label][1]} है।"),
    ]
    _tag(qa, {
        when_q[0]: ("rivals.case_when", ("close" if close else "window") if first else
                    ("close_none" if close else "none"), {"windows": windows}),
        "Settle or fight": ("rivals.settle", settle, {}),
        "What does the chart say about this dispute": (f"rivals.case_area.{kind}", label, {"case_area": area}),
    })
    return qa


# ================================================================= F. Property
def property_(r):
    l4 = r.lord(4)
    score = r.hscore(4) + r.strength(l4)[0] + (1 if r.strength("Mars")[0] >= 1 else 0)
    lvl, words = r.judge("property")["label"], r.judge("property")["words"]   # judgement layer
    inherit = r.touches(l4, 8) or r.touches(r.lord(8), 4) or r.house_of(l4) == 9
    dispute = any(p in r.occupants(4) for p in ("Mars", "Saturn", "Rahu")) or r.house_of(l4) == 6
    vehicles = r.strength("Venus")[0] >= 1 or r.touches("Venus", 4)
    windows = r.periods([l4], ["Moon", "Mars", "Venus"] + r.occupants(4), topic="property",
                        by_age=(r.age + NEAR_YEARS) if r.age is not None else None)   # karakas of the 4th
    qa = [
        _qa(*(("Is owning a house or land indicated?", "क्या अपना घर या ज़मीन होने का संकेत है?")
              if (r.profile or {}).get("residence") == "village" else
              ("Is owning a house indicated?", "क्या अपना घर बनने का संकेत है?")),
            f"Owning property shows {words[0]}.", f"सम्पत्ति के स्वामित्व में {words[1]}।"),
        *([_qa(*(("When is buying a house or land best supported?", "घर या ज़मीन खरीदने के लिए अनुकूल समय कब है?")
                 if (r.profile or {}).get("residence") == "village" else
                 ("When is buying a home best supported?", "घर खरीदने के लिए अनुकूल समय कब है?")),
               *(pair(f"The period that best supports buying property is {r.period_text(windows[0], 'en')}.",
                      f"सम्पत्ति खरीदने के लिए सबसे सहायक अवधि {r.period_text(windows[0], 'hi')} है।") if windows else
                 pair("No coming period links the planets of property strongly.",
                      "कोई आने वाली अवधि सम्पत्ति के ग्रहों को प्रबलता से नहीं जोड़ती।")))]
          if r.age is None or r.age < 65 else []),             # owner review 1 Dec 2026: "when?" is the question
        _qa("Inherited property?", "पैतृक सम्पत्ति?",
            "There is a link between the 4th house and the 8th or 9th, which raises the chance of family or inherited "
            "property." if inherit else "No strong sign of inherited property; property comes mainly from your own "
            "effort.", "चतुर्थ भाव का अष्टम या नवम से सम्बन्ध पैतृक सम्पत्ति की सम्भावना बढ़ाता है।" if inherit else
            "पैतृक सम्पत्ति का प्रबल संकेत नहीं; सम्पत्ति मुख्यतः अपने प्रयास से।"),
        _qa("Property disputes?", "सम्पत्ति विवाद?",
            "Check papers carefully before buying; some chance of disagreements over property." if dispute else
            "No marked sign of property disputes.", "खरीदने से पहले कागज़ ध्यान से जाँचें; सम्पत्ति पर मतभेद की कुछ "
            "सम्भावना।" if dispute else "सम्पत्ति विवाद का विशेष संकेत नहीं।"),
        _qa("Vehicles and comforts?", "वाहन और सुख-सुविधा?",
            "Venus supports vehicles and comforts." if vehicles else "Comforts come steadily with income.",
            "शुक्र वाहन और सुख-सुविधा के लिए अनुकूल हैं।" if vehicles else "सुख-सुविधा आय के साथ धीरे-धीरे आती है।"),
    ]
    _tag(qa, {
        "Is owning a house": ("property.own", lvl, {}),
        "When is buying": ("property.when", "window" if windows else "none", {}),
        "Inherited property": ("property.inherit", "yes" if inherit else "no", {}),
        "Property disputes": ("property.disputes", "yes" if dispute else "no", {}),
        "Vehicles and": ("property.vehicles", "yes" if vehicles else "no", {}),
    })
    why = [_house_line(r, 4), pair(f"Land - {r.strength_note('Mars', 'en')}", f"भूमि - {r.strength_note('Mars', 'hi')}"),
           pair(f"Vehicles - {r.strength_note('Venus', 'en')}", f"वाहन - {r.strength_note('Venus', 'hi')}")]
    if r.houses:
        why.append(pair(r.houses[3]["varga"][0], r.houses[3]["varga"][1]))
    summary = pair(f"Property: {words[0]}.", f"सम्पत्ति: {words[1]}।")
    caveats = [pair("No chart guarantees buying property; the periods show when the effort is better supported.",
                    "कोई कुण्डली सम्पत्ति खरीद की गारंटी नहीं देती; अवधियाँ बताती हैं कि कब प्रयास को अधिक सहारा है।")]
    return topic("property", pair("Property, land, house and vehicles", "भूमि, भवन एवं वाहन"), summary, qa, why,
                 caveats, "tradition", _timing_lines(r, windows), [TRAD, LEVELS_NOTE])


# ================================================================= G. Children and family
def _later_part(r, w, carriers):
    """Children's best window when it is the very sub-period that is marriage's best window (no other one carries
    children): its later part, from the first Pratyantar dasha in its second half whose lord carries children (the
    5th lord, Jupiter or a 5th-house planet), else from its midpoint, to its end. Kept at least MIN_WINDOW_MONTHS
    long. Marked "after_marriage" so the window reads as following the marriage period, not repeating it."""
    from ..pdf.kundali_report import _pratyantar
    md = next((b for b in r.dashas if (b.get("mahadasha") or {}).get("planet") == w["md"] and any(
        a.get("planet") == w["ads"][0] and a.get("start_date") and a["start_date"].date().isoformat() == w["key"][2]
        for a in b.get("antardashas") or [])), None)
    ad = next((a for a in (md or {}).get("antardashas") or [] if a.get("planet") == w["ads"][0] and
               a["start_date"].date().isoformat() == w["key"][2]), None)
    mid = w["start"] + (w["end"] - w["start"]) / 2
    start = mid
    if ad:
        pds = [p for p in _pratyantar(ad) if p["planet"] in carriers and p["start_date"] >= mid]
        if pds:
            start = pds[0]["start_date"]
    start = min(start, w["end"] - timedelta(days=30.44 * MIN_WINDOW_MONTHS))
    if start <= w["start"]:          # too short to split: the same window, which the Top 10 will not print twice
        return w
    return dict(w, start=start, after_marriage=True, key=w["key"] + ("later",))


def children(r):
    l5 = r.lord(5)
    score = r.hscore(5) + r.strength("Jupiter")[0]
    lvl, words = r.judge("children")["label"], r.judge("children")["words"]   # judgement layer
    slow = [p for p in r.occupants(5) if p in ("Saturn", "Rahu", "Ketu")] + \
           (["lord"] if r.house_of(l5) in DUSTHANA else [])
    m = (r.windows.get("marriage") or {})
    m_best = (m.get("kept") or [None])[0]
    unmarried = ((m.get("branch") or "").startswith("first_marriage") or m.get("branch") in ("arranging", "engaged")
                 or r.branch("children") == "after_remarriage")       # children follow the (new) marriage window
    m_age = (m_best["start"] - r.birth).days / 365.25 if m_best and r.birth else None
    near = (max(34, (m_age if unmarried and m_age else r.age or 0) + 6)
            if r.branch("children") in ("having", "having_if", "after_marriage", "after_remarriage") else
            (r.age or 0) + NEAR_YEARS)          # a parent: their children's progress in the next ten years
    windows = r.periods([l5], ["Jupiter"] + r.occupants(5), min_age=21, topic="children", by_age=near,
                        avoid=[m_best] if m_best else (), after=m_best["start"] if m_best and unmarried else None)
    if (windows and m_best and unmarried and windows[0]["key"] == m_best["key"] and
            r.branch("children") in ("having", "having_if", "after_marriage", "after_remarriage")):
        windows[0] = _later_part(r, windows[0], [l5, "Jupiter"] + r.occupants(5))
    family = level(r.hscore(2))[1]
    mother, father = level(r.hscore(4) + r.strength("Moon")[0])[1], level(r.hscore(9) + r.strength("Sun")[0])[1]
    duties = r.house_of("Saturn") in (2, 4) or r.lord(10) == r.lord(4)
    br = r.branch("children")
    first = windows[0] if windows else None
    having = br.startswith("having") or br.startswith("after_")
    ages = None
    if first and r.birth and having and r.age < 40:
        ages = (int((first["start"] - r.birth).days / 365.25), int((first["end"] - r.birth).days / 365.25))
    pt_en = (r.period_text(first, "en") + (f" (about age {_age_span(*ages)})" if ages else "")) if first else ""
    pt_hi = (r.period_text(first, "hi") + (f" (लगभग {_age_span(*ages)} वर्ष की आयु)" if ages else "")) if first else ""
    none = pair("No coming dasha period links these planets strongly.", "कोई आने वाली दशा इन ग्रहों को प्रबलता से नहीं जोड़ती।")
    when = {
        "having": (("When is the time favourable for children?", "सन्तान के लिए अनुकूल समय कब है?"),
                   pair(f"The favourable period is {pt_en}.", f"अनुकूल अवधि {pt_hi} है।")),
        "having_if": (("When is the time favourable for children?", "सन्तान के लिए अनुकूल समय कब है?"),
                      pair(f"If you are planning a family, the favourable period is {pt_en}.",
                           f"यदि आप परिवार बढ़ाने की योजना बना रहे हैं, तो अनुकूल अवधि {pt_hi} है।")),
        # owner review 1 Dec 2026: children are read as after the wedding (or a new marriage), never before it
        "after_marriage": (("After marriage, when is the time favourable for children?",
                            "विवाह के बाद सन्तान के लिए अनुकूल समय कब है?"),
                           pair(f"After marriage, the favourable period for children is {pt_en}.",
                                f"विवाह के बाद सन्तान के लिए अनुकूल अवधि {pt_hi} है।")),
        "after_remarriage": (("If you marry again, when is the time favourable for children?",
                              "यदि पुनः विवाह हो, तो सन्तान के लिए अनुकूल समय कब है?"),
                             pair(f"If you marry again, the favourable period for children is {pt_en}.",
                                  f"यदि पुनः विवाह हो, तो सन्तान के लिए अनुकूल अवधि {pt_hi} है।")),
        "welfare": (("Which periods favour your children's progress?", "कौन-सी अवधि आपकी सन्तान की उन्नति के लिए अनुकूल है?"),
                    pair(f"Periods good for your children's progress and your bond with them: {pt_en}.",
                         f"आपकी सन्तान की उन्नति और उनसे आपके सम्बन्ध के लिए अच्छी अवधि: {pt_hi}।")),
        "welfare_if": (("If you have children, which periods favour them?", "यदि सन्तान है, तो कौन-सी अवधि उनके लिए अनुकूल है?"),
                       pair(f"If you have children, these periods favour their progress: {pt_en}.",
                            f"यदि आपकी सन्तान है, तो ये अवधि उनकी उन्नति के लिए अनुकूल हैं: {pt_hi}।")),
        "grandchildren": (("Which periods favour your children's and grandchildren's progress?",
                           "कौन-सी अवधि आपकी सन्तान और नाती-पोतों की उन्नति के लिए अनुकूल है?"),
                          pair(f"Periods good for the progress of your children and grandchildren, and for your bond "
                               f"with the younger family: {pt_en}.",
                               f"आपकी सन्तान और नाती-पोतों की उन्नति, और परिवार की नई पीढ़ी से आपके सम्बन्ध के लिए अच्छी "
                               f"अवधि: {pt_hi}।")),
        "family": (("Which periods favour family life?", "कौन-सी अवधि पारिवारिक जीवन के लिए अनुकूल है?"),
                   pair(f"Periods that favour family life and close relationships: {pt_en}.",
                        f"पारिवारिक जीवन और निकट सम्बन्धों के लिए अनुकूल अवधि: {pt_hi}।")),
    }[br]
    head_q = (("What does the chart say about your children?", "आपकी सन्तान के बारे में क्या संकेत हैं?")
              if br == "welfare" else
              ("What does the chart say about your children and grandchildren?",
               "आपकी सन्तान और नाती-पोतों के बारे में क्या संकेत हैं?") if br == "grandchildren" else
              ("What does the chart say about the younger family?", "परिवार की नई पीढ़ी के बारे में क्या संकेत हैं?")
              if br == "family" else ("What does the chart say about children?", "सन्तान के बारे में क्या संकेत हैं?"))
    qa = [
        _qa(head_q[0], head_q[1], f"The 5th house and Jupiter show {words[0]}.", f"पंचम भाव और गुरु में {words[1]} है।"),
        _qa(when[0][0], when[0][1], *(when[1] if first else none)),
    ]
    if having:
        cond_en = {"having_if": "If you are planning a family: s", "after_marriage": "After marriage: s",
                   "after_remarriage": "If you marry again: s"}.get(br, "S")
        cond_hi = {"having_if": "यदि आप परिवार की योजना बना रहे हैं: ", "after_marriage": "विवाह के बाद: ",
                   "after_remarriage": "यदि पुनः विवाह हो: "}.get(br, "")
        qa.append(_qa("Any delay?", "क्या विलम्ब?",
                      f"{cond_en}ome patience may be needed (" + _and([("the 5th lord in a hidden house" if s == "lord"
                                                                       else f"{_pl(s, 'en')} in the 5th")
                                                                      for s in slow], "en") +
                      "). For any health concern, consult a doctor." if slow else "No marked sign of delay.",
                      f"{cond_hi}कुछ धैर्य की आवश्यकता हो सकती है (" + _and([("पंचमेश दुःस्थान में" if s == "lord" else
                                                                         f"पंचम में {_pl(s, 'hi')}") for s in slow], "hi")
                      + ")। स्वास्थ्य सम्बन्धी किसी चिन्ता के लिए चिकित्सक से मिलें।" if slow else
                      "विलम्ब का विशेष संकेत नहीं।"))
    qa += [
        _qa("Family life?", "पारिवारिक जीवन?", f"The 2nd house (family) shows {family[0]}.",
            f"द्वितीय भाव (कुटुम्ब) में {family[1]}।"),
        _qa("Relationship with parents?", "माता-पिता से सम्बन्ध?",
            f"With the mother (4th house, Moon): {mother[0]}; with the father (9th house, Sun): {father[0]}.",
            f"माता से (चतुर्थ भाव, चन्द्र): {mother[1]}; पिता से (नवम भाव, सूर्य): {father[1]}।"),
        _qa("Are family responsibilities prominent?", "क्या पारिवारिक उत्तरदायित्व प्रमुख हैं?",
            "Yes, family duties are likely to weigh noticeably in life." if duties else "Family duties are of the "
            "usual kind.", "हाँ, पारिवारिक उत्तरदायित्व जीवन में उल्लेखनीय रहेंगे।" if duties else
            "पारिवारिक उत्तरदायित्व सामान्य प्रकार के हैं।"),
    ]
    _tag(qa, {
        head_q[0]: ("children.head", lvl, {}),
        when[0][0]: ("children.when", "window" if first else "none", {}),
        "Any delay": ("children.delay", "yes" if slow else "no", {}),
        "Family life": ("children.family", level(r.hscore(2))[0], {}),
        "Relationship with parents": ("children.parents", "any", {"mother": mother, "father": father}),
        "Are family responsibilities": ("children.duties", "yes" if duties else "no", {}),
    })
    why = [_house_line(r, 5), pair(r.strength_note('Jupiter', 'en'), r.strength_note('Jupiter', 'hi'))]
    if r.houses:
        why.append(pair(r.houses[4]["varga"][0].split(". In the Siddhamsha")[0],
                        r.houses[4]["varga"][1].split("। विद्या की सिद्धांश")[0]))
    summary = pair(f"Children and family: {words[0]}.", f"सन्तान और परिवार: {words[1]}।")
    caveats = [pair("This is a traditional reading, never a medical or fertility prediction.",
                    "यह पारम्परिक विचार है, कभी भी चिकित्सकीय या प्रजनन सम्बन्धी फलकथन नहीं।")]
    return topic("children", pair("Children and family", "संतान एवं परिवार"), summary, qa, why, caveats, "tradition",
                 _timing_lines(r, windows), [TRAD, LEVELS_NOTE])


# ================================================================= H. Education
def education(r):
    score = r.hscore(4) + r.hscore(5) + (r.strength("Mercury")[0] + r.strength("Jupiter")[0])
    lvl, words = r.judge("education")["label"], r.judge("education")["words"]   # judgement layer
    higher = r.hscore(9) >= 1 or r.touches("Jupiter", 9)
    tech = any(r.touches(p, h) for p in ("Mars", "Saturn", "Rahu") for h in (4, 5))
    prof = r.strength("Mercury")[0] >= 1 or r.touches("Mercury", 5)
    acad = r.strength("Jupiter")[0] >= 1 or r.touches("Jupiter", 5)
    breaks = [p for p in r.occupants(4) + r.occupants(5) if p in ("Rahu", "Ketu", "Saturn")]
    abroad = r.touches(r.lord(12), 4) or r.touches(r.lord(12), 9) or r.house_of("Rahu") in (4, 9, 12) and higher
    kinds_en = [k for k, ok in (("technical", tech), ("professional (commerce, law, management)", prof),
                                ("academic", acad)) if ok]
    kinds_hi = [k for k, ok in (("तकनीकी", tech), ("व्यावसायिक (वाणिज्य, कानून, प्रबन्धन)", prof), ("शैक्षणिक", acad)) if ok]
    windows = r.periods([r.lord(4), r.lord(5)], ["Mercury", "Jupiter"], limit=2, topic="education",
                        by_age=max(22, r.age + 5) if r.age is not None and r.branch("education") == "studies" else None)
    br = r.branch("education")
    first = windows[0] if windows else None
    qa = [
        _qa("Learning aptitude?", "सीखने की क्षमता?", f"Learning shows {words[0]} (Mercury: {r.strength('Mercury')[1]}, "
            f"Jupiter: {r.strength('Jupiter')[1]}).", f"विद्या में {words[1]} है।"),
        _qa("Which fields of study?", "किन विषयों में पढ़ाई?",
            (_cap(_and(kinds_en, "en")) + " studies are supported.") if kinds_en else "Any field you are drawn to; "
            "no single kind stands out.", (_and(kinds_hi, "hi") + " शिक्षा अनुकूल है।") if kinds_hi else
            "जिस विषय में रुचि हो; कोई एक प्रकार विशेष नहीं।"),
    ]
    if br == "learning":       # past the age of formal studies: courses, self-study, teaching
        qa.append(_qa("Learning later in life?", "जीवन में आगे सीखना?",
                      "Courses, self-study or teaching others are supported" +
                      (f", especially in {r.period_text(first, 'en')}." if first else "."),
                      "पाठ्यक्रम, स्वाध्याय या दूसरों को पढ़ाना अनुकूल है" +
                      (f", विशेषकर {r.period_text(first, 'hi')} में।" if first else "।")))
    else:
        qa += [
        _qa("Higher studies?", "उच्च शिक्षा?", "Higher studies are supported." if higher else
            "Higher studies are possible with steady effort.", "उच्च शिक्षा अनुकूल है।" if higher else
            "निरन्तर प्रयास से उच्च शिक्षा सम्भव।"),
        _qa("When are studies best supported?", "पढ़ाई के लिए सबसे अनुकूल समय कब?",
            (f"{r.period_text(first, 'en')} (about age {_age_span(int((first['start'] - r.birth).days / 365.25), int((first['end'] - r.birth).days / 365.25))})." if first and r.birth else
             "No coming period stands out; steady study counts most."),
            (f"{r.period_text(first, 'hi')} (लगभग {_age_span(int((first['start'] - r.birth).days / 365.25), int((first['end'] - r.birth).days / 365.25))} वर्ष की आयु)।" if first and r.birth else
             "कोई आने वाली अवधि विशेष नहीं; निरन्तर अध्ययन सबसे महत्वपूर्ण है।")),
        _qa("Breaks in education?", "पढ़ाई में रुकावट?",
            f"{_pls(breaks, 'en')} in the 4th or 5th house can bring a break or change of subject; it can be made up."
            if breaks else "No marked sign of breaks.",
            f"चतुर्थ या पंचम में {_pls(breaks, 'hi')} पढ़ाई में विराम या विषय-परिवर्तन ला सकते हैं; इसकी भरपाई सम्भव है।"
            if breaks else "रुकावट का विशेष संकेत नहीं।"),
        _qa("Education abroad?", "विदेश में शिक्षा?", "There is a link for study abroad." if abroad else
            "No strong link for study abroad.", "विदेश में शिक्षा का सम्बन्ध है।" if abroad else
            "विदेश में शिक्षा का प्रबल सम्बन्ध नहीं।"),
        ]
    _tag(qa, {
        "Learning aptitude": ("education.aptitude", lvl, {}),
        "Which fields of study": ("education.fields", "kinds" if kinds_en else "open",
                                  {"kinds": pair(_and(kinds_en, "en"), _and(kinds_hi, "hi")) if kinds_en else None}),
        "Learning later": ("education.later", "window" if first else "none", {}),
        "Higher studies": ("education.higher", "yes" if higher else "no", {}),
        "When are studies": ("education.when", "window" if first else "none", {}),
        "Breaks in": ("education.breaks", "yes" if breaks else "no",
                      {"names": pair(_pls(breaks, "en"), _pls(breaks, "hi")) if breaks else None}),
        "Education abroad": ("education.abroad", "yes" if abroad else "no", {}),
    })
    why = [_house_line(r, 4), _house_line(r, 5), _house_line(r, 9)]
    if r.houses and "Siddhamsha" in r.houses[4]["varga"][0]:
        why.append(pair("In the Siddhamsha (D24)" + r.houses[4]["varga"][0].split("In the Siddhamsha (D24)")[1],
                        "विद्या की सिद्धांश (D24)" + r.houses[4]["varga"][1].split("विद्या की सिद्धांश (D24)")[1]))
    summary = pair(f"Education: {words[0]}" + (f"; {kinds_en[0]} studies supported" if kinds_en else "") + ".",
                   f"शिक्षा: {words[1]}" + (f"; {kinds_hi[0]} शिक्षा अनुकूल" if kinds_hi else "") + "।")
    return topic("education", pair("Education and higher studies", "शिक्षा एवं विद्या"), summary, qa, why,
                 [pair("Interest and hard work count for more than any placement.", "किसी भी ग्रह स्थिति से अधिक रुचि और "
                       "परिश्रम मायने रखते हैं।")], "tradition", _timing_lines(r, windows), [TRAD, LEVELS_NOTE])


# ================================================================= I. Foreign
def foreign(r):
    l12, l9 = r.lord(12), r.lord(9)
    travel = r.touches(l12, 9) or r.touches(l9, 12) or r.house_of("Rahu") in (9, 12) or r.house_of(l12) in (1, 9)
    work = r.touches(r.lord(10), 12) or r.house_of(l12) == 10 or r.house_of("Rahu") == 10
    settle = r.house_of(r.lord(1)) == 12 or r.house_of(r.lord(4)) == 12 or r.house_of(l12) in (1, 4)
    windows = r.periods([l12, l9], ["Rahu"], limit=3, topic="foreign")
    kind = ("settlement" if settle and (travel or work) else "work" if work else "travel" if travel else "none")
    kind_t = {"settlement": pair("long stays or settling abroad", "विदेश में लम्बा निवास या बसना"),
              "work": pair("work abroad or with foreign links", "विदेश में या विदेशी सम्बन्धों से काम"),
              "travel": pair("travel abroad rather than settling", "बसने के बजाय विदेश यात्रा"),
              "none": pair("life mainly in your own country", "जीवन मुख्यतः अपने देश में")}[kind]
    if r.branch("foreign") == "abroad":       # owner review 1 Dec 2026: the customer already lives outside India
        return _foreign_abroad(r, travel, work, settle, kind, windows)
    qa = [
        _qa("Is foreign travel indicated?", "क्या विदेश यात्रा का संकेत है?",
            "Yes." if travel or work or settle else "Not strongly; trips are possible but not a theme of the chart.",
            "हाँ।" if travel or work or settle else "प्रबल नहीं; यात्राएँ सम्भव हैं पर कुण्डली का मुख्य विषय नहीं।"),
        _qa("Work abroad?", "विदेश में काम?", "Indicated." if work else "Not strongly indicated.",
            "संकेत है।" if work else "प्रबल संकेत नहीं।"),
        _qa("Settling abroad or only travel?", "विदेश में बसना या केवल यात्रा?",
            f"The chart leans to {kind_t[0]}.", f"कुण्डली {kind_t[1]} की ओर झुकती है।"),
    ]
    _tag(qa, {
        "Is foreign travel": ("foreign.travel", "yes" if travel or work or settle else "no", {}),
        "Work abroad": ("foreign.work", "yes" if work else "no", {}),
        "Settling abroad": ("foreign.settle", kind, {}),
    })
    why = [_house_line(r, 12), _house_line(r, 9), pair(f"Rahu in the {_hen(r.house_of('Rahu'))}",
                                                       f"राहु {_hhi(r.house_of('Rahu'))} में")]
    summary = pair(f"Foreign lands: the chart leans to {kind_t[0]}.", f"विदेश: कुण्डली {kind_t[1]} की ओर झुकती है।")
    return topic("foreign", pair("Foreign travel and settlement", "विदेश यात्रा एवं विदेश में निवास"), summary, qa,
                 why, [pair("Visa rules, family and work decide the actual move.", "वास्तविक प्रवास वीज़ा नियम, परिवार "
                            "और काम तय करते हैं।")], "tradition", _timing_lines(r, windows), [TRAD])


def _foreign_abroad(r, travel, work, settle, kind, windows):
    """Foreign topic for a customer living outside India: staying and settling there, or a return home."""
    stay = kind in ("settlement", "work")
    qa = [
        _qa("Does the chart support your life abroad?", "क्या कुण्डली विदेश में आपके जीवन का साथ देती है?",
            "Yes, the chart supports living and working away from your birthplace." if (travel or work or settle) else
            "Only partly: the chart keeps strong ties with your homeland, so stay connected with it.",
            "हाँ, कुण्डली जन्मस्थान से दूर रहने और काम करने का साथ देती है।" if (travel or work or settle) else
            "आंशिक रूप से: कुण्डली मातृभूमि से गहरे सम्बन्ध रखती है, अतः उससे जुड़े रहें।"),
        _qa("Settling where you are, or returning home?", "जहाँ हैं वहीं बसना, या घर लौटना?",
            "The chart leans to a long stay or settling where you are." if stay else
            "The chart leans to returning to your home country in time, or keeping a home base there.",
            "कुण्डली जहाँ आप हैं वहीं लम्बे निवास या बसने की ओर झुकती है।" if stay else
            "कुण्डली समय के साथ स्वदेश लौटने, या वहाँ एक घर बनाए रखने की ओर झुकती है।"),
    ]
    _tag(qa, {"Does the chart support your life": ("foreign.travel", "yes" if (travel or work or settle) else "no", {}),
              "Settling where you are": ("foreign.settle", kind, {})})
    why = [_house_line(r, 12), _house_line(r, 9), _house_line(r, 4)]
    summary = (pair("Life abroad: the chart leans to settling where you are.", "विदेश में जीवन: कुण्डली वहीं बसने की ओर "
                    "झुकती है।") if stay else
               pair("Life abroad: the chart keeps strong ties with home, with a return in time.",
                    "विदेश में जीवन: कुण्डली स्वदेश से गहरे सम्बन्ध और समय के साथ वापसी की ओर झुकती है।"))
    return topic("foreign", pair("Foreign travel and settlement", "विदेश यात्रा एवं विदेश में निवास"), summary, qa,
                 why, [pair("Visa rules, family and work decide the actual move.", "वास्तविक प्रवास वीज़ा नियम, परिवार "
                            "और काम तय करते हैं।")], "tradition", _timing_lines(r, windows), [TRAD])


# ================================================================= J. Health
SIGN_DOSHA = ["pitta", "vata", "mixed", "kapha", "pitta", "vata", "mixed", "kapha", "pitta", "vata", "mixed", "kapha"]
DOSHA_WORDS = {"pitta": pair("warm (pitta) constitution: active, sharp, needs to avoid overheating and anger",
                             "उष्ण (पित्त) प्रकृति: सक्रिय, तीक्ष्ण; अधिक गर्मी और क्रोध से बचें"),
               "vata": pair("airy (vata) constitution: quick, light, needs regular routine and rest",
                            "वात प्रकृति: तेज़, हल्की; नियमित दिनचर्या और विश्राम आवश्यक"),
               "kapha": pair("steady (kapha) constitution: strong stamina, needs exercise and light food",
                             "कफ प्रकृति: अच्छी सहनशक्ति; व्यायाम और हल्का भोजन आवश्यक"),
               "mixed": pair("balanced (mixed) constitution", "सम (मिश्रित) प्रकृति")}


def health(r):
    l1 = r.lord(1)
    score = r.hscore(1) + r.strength(l1)[0] + r.strength("Sun")[0] + r.strength("Moon")[0]
    lvl, words = r.judge("health")["label"], r.judge("health")["words"]   # judgement layer
    windows = r.periods([r.lord(6), r.lord(8)], r.occupants(6) + r.occupants(8), limit=2, topic="health",
                        by_age=(r.age + NEAR_YEARS) if r.age is not None else None)     # care in the coming years
    qa = [
        _qa("General constitution?", "सामान्य प्रकृति?",
            f"Traditionally ({_sg(r.asc, 'en')} Lagna): {DOSHA_WORDS[SIGN_DOSHA[r.asc]][0]}.",
            f"परम्परा में ({_sg(r.asc, 'hi')} लग्न): {DOSHA_WORDS[SIGN_DOSHA[r.asc]][1]}।"),
        _qa("Vitality and resilience?", "ओज और रोग-प्रतिरोध?",
            f"Vitality (Lagna, its lord {_pl(l1, 'en')}, Sun, Moon) shows {words[0]}.",
            f"ओज (लग्न, लग्नेश {_pl(l1, 'hi')}, सूर्य, चन्द्र) में {words[1]}।"),
        _qa("When to take extra care?", "कब अधिक ध्यान रखें?",
            ("In " + "; ".join(r.period_text(w, "en") for w in windows) + ", give rest, routine and check-ups more "
             "attention.") if windows else "No particular period stands out; keep a steady routine.",
            ("इन अवधियों में विश्राम, दिनचर्या और जाँच पर अधिक ध्यान दें: " + "; ".join(r.period_text(w, "hi") for w in windows)
             + "।") if windows else "कोई विशेष अवधि नहीं; नियमित दिनचर्या रखें।"),
    ]
    _tag(qa, {
        "General constitution": ("health.constitution", SIGN_DOSHA[r.asc], {"lagna": pair(_sg(r.asc, "en"),
                                                                                         _sg(r.asc, "hi"))}),
        "Vitality and": ("health.vitality", lvl, {}),
        "When to take extra care": ("health.care", "window" if windows else "none", {}),
    })
    why = [_house_line(r, 1), pair(r.strength_note('Sun', 'en'), r.strength_note('Sun', 'hi')),
           pair(r.strength_note('Moon', 'en'), r.strength_note('Moon', 'hi'))]
    summary = pair(f"Health and vitality: {words[0]}.", f"स्वास्थ्य और ओज: {words[1]}।")
    caveats = [pair("This is not a medical reading. It never diagnoses illness or predicts lifespan; see a doctor "
                    "for any health question.", "यह चिकित्सकीय विचार नहीं है। यह न रोग बताता है न आयु; स्वास्थ्य के किसी "
                    "भी प्रश्न के लिए चिकित्सक से मिलें।")]
    return topic("health", pair("Health and vitality", "स्वास्थ्य एवं आयुबल"), summary, qa, why, caveats, "tradition",
                 _timing_lines(r, windows), [TRAD, pair("Sign constitutions (pitta, vata, kapha) as traditionally "
                                                        "assigned to the signs.", "राशियों की पारम्परिक प्रकृति (पित्त, वात, कफ)।")])


# ================================================================= K. Personality (12 items)
# Appearance by rising sign, as commonly taught: ONLY height, build and frame, face, complexion, eyes and hair, each
# named explicitly ("a round face with soft features", not "soft, round features"). Never any other part of the
# body, even where a classical text describes one (compose.appearance_ok() is the check). Then the temperament.
LAGNA_TRAITS = [
    pair("a medium, wiry build, a long face and sharp eyes; bold, pioneering, impatient at times",
         "मध्यम, फुर्तीली देह, लम्बा चेहरा और तेज़ आँखें; साहसी, अग्रणी, कभी अधीर"),
    pair("a sturdy, well-set build, a broad face and large, pleasant eyes; calm, patient, fond of comfort and beauty",
         "मज़बूत, गठी हुई देह, चौड़ा चेहरा और बड़ी, सुन्दर आँखें; शान्त, धैर्यवान, सुख और सौन्दर्य प्रिय"),
    pair("a tall, slim build, an expressive face and lively eyes; curious, talkative, quick to learn",
         "लम्बी, दुबली देह, भावपूर्ण चेहरा और चंचल आँखें; जिज्ञासु, बातूनी, जल्दी सीखने वाले"),
    pair("a round face with soft features and a medium build; caring, emotional, attached to home",
         "गोल चेहरा, कोमल नैन-नक्श और मध्यम देह; स्नेही, भावुक, घर से जुड़े"),
    pair("a strong, broad-framed build, a dignified face and thick hair; generous, proud, a natural leader",
         "मज़बूत, चौड़े ढाँचे की देह, गरिमामय चेहरा और घने बाल; उदार, स्वाभिमानी, स्वाभाविक नेता"),
    pair("a slim, neat build, a youthful face and clear eyes; careful, analytical, helpful",
         "दुबली, सुव्यवस्थित देह, युवा चेहरा और स्पष्ट आँखें; सावधान, विश्लेषक, सहायक"),
    pair("a well-proportioned medium build, a pleasant, balanced face and a clear complexion; fair-minded, "
         "diplomatic, sociable",
         "सन्तुलित मध्यम देह, सुखद, सौम्य चेहरा और साफ़ रंगत; न्यायप्रिय, कूटनीतिक, मिलनसार"),
    pair("a medium, solid build, a strong face and intense eyes; deep, private, determined",
         "मध्यम, ठोस देह, दृढ़ चेहरा और गहरी आँखें; गम्भीर, अंतर्मुखी, दृढ़ निश्चयी"),
    pair("a tall, well-built frame, an open face and a broad forehead; optimistic, principled, fond of learning and "
         "travel",
         "लम्बा, सुगठित ढाँचा, खुला चेहरा और चौड़ा माथा; आशावादी, सिद्धान्तवादी, ज्ञान और यात्रा प्रिय"),
    pair("a lean, wiry build, a long, serious face and deep-set eyes; practical, hard-working, ambitious",
         "दुबली, फुर्तीली देह, लम्बा, गम्भीर चेहरा और गहरी आँखें; व्यावहारिक, परिश्रमी, महत्वाकांक्षी"),
    pair("a tall build, a distinctive, long face and a clear gaze; independent, idealistic, humanitarian",
         "लम्बी देह, विशिष्ट, लम्बा चेहरा और स्पष्ट दृष्टि; स्वतन्त्र, आदर्शवादी, मानवतावादी"),
    pair("a medium, soft build, a gentle face and large, dreamy eyes; kind, imaginative, spiritual",
         "मध्यम, कोमल देह, सौम्य चेहरा और बड़ी, स्वप्निल आँखें; दयालु, कल्पनाशील, आध्यात्मिक"),
]
MOON_TRAITS = [
    pair("quick feelings, enthusiastic, gets over things fast", "तीव्र भावनाएँ, उत्साही, बातें जल्दी भूलने वाले"),
    pair("steady, contented, loyal in feeling", "स्थिर, सन्तुष्ट, भावना में निष्ठावान"),
    pair("restless mind, witty, needs variety", "चंचल मन, विनोदी, विविधता चाहने वाले"),
    pair("deeply sensitive, nurturing, moody at times", "अति संवेदनशील, पालन करने वाले, कभी मनमौजी"),
    pair("warm-hearted, proud, likes appreciation", "उदार हृदय, स्वाभिमानी, प्रशंसा प्रिय"),
    pair("thoughtful, a worrier at times, practical in feeling", "विचारशील, कभी चिन्तित, भावना में व्यावहारिक"),
    pair("seeks harmony, dislikes conflict, gracious", "सामंजस्य चाहने वाले, टकराव से दूर, शालीन"),
    pair("intense, private feelings, strong intuition", "गहरी, गोपनीय भावनाएँ, प्रबल अन्तर्ज्ञान"),
    pair("cheerful, frank, values freedom", "प्रसन्नचित्त, स्पष्टवादी, स्वतन्त्रता प्रिय"),
    pair("reserved, responsible, controls feelings", "संयमी, उत्तरदायी, भावनाओं पर नियन्त्रण"),
    pair("detached, friendly, thinks of the wider good", "तटस्थ, मित्रवत, व्यापक हित सोचने वाले"),
    pair("compassionate, dreamy, absorbs others' moods", "करुणामय, स्वप्निल, दूसरों के भाव ग्रहण करने वाले"),
]
GANA_WORDS = {"Deva": pair("Deva gana: gentle, generous, refined", "देव गण: सौम्य, उदार, परिष्कृत"),
              "Manushya": pair("Manushya gana: balanced, practical, ambitious", "मनुष्य गण: सन्तुलित, व्यावहारिक, महत्वाकांक्षी"),
              "Rakshasa": pair("Rakshasa gana: bold, independent, strong-willed", "राक्षस गण: साहसी, स्वतन्त्र, दृढ़ इच्छा वाले")}
VARA_WORDS = {
    "Sunday": pair("born on Sunday (the Sun's day): self-reliant, dignified", "रविवार (सूर्य का दिन): आत्मनिर्भर, गरिमामय"),
    "Monday": pair("born on Monday (the Moon's day): gentle, sociable", "सोमवार (चन्द्र का दिन): कोमल, मिलनसार"),
    "Tuesday": pair("born on Tuesday (Mars's day): energetic, courageous", "मंगलवार (मंगल का दिन): ऊर्जावान, साहसी"),
    "Wednesday": pair("born on Wednesday (Mercury's day): clever, good with words", "बुधवार (बुध का दिन): चतुर, वाक्पटु"),
    "Thursday": pair("born on Thursday (Jupiter's day): wise, respected", "गुरुवार (गुरु का दिन): ज्ञानी, सम्मानित"),
    "Friday": pair("born on Friday (Venus's day): artistic, pleasant", "शुक्रवार (शुक्र का दिन): कलाप्रिय, मधुर"),
    "Saturday": pair("born on Saturday (Saturn's day): patient, hard-working", "शनिवार (शनि का दिन): धैर्यवान, परिश्रमी"),
}


def personality(r):
    """The twelve personality items: section K's ten, plus birth nakshatra/pada and birth panchang."""
    l1, moon = r.lord(1), r.signs["Moon"]
    in1 = [p for p in r.occupants(1)]
    most = max(range(1, 13), key=lambda h: (len(r.occupants(h)), -h))
    rep = level(r.hscore(10) + r.strength("Sun")[0])[1]
    # final review 6: name the factor that fired, not the list of possible ones
    spirit_why = []
    if r.touches("Jupiter", 9):
        spirit_why.append(pair("Jupiter, the planet of wisdom, touches your 9th house of faith",
                               "ज्ञान के ग्रह गुरु आपके धर्म के नवम भाव को स्पर्श करते हैं"))
    if r.house_of("Ketu") in (9, 12):
        spirit_why.append(pair(f"Ketu, the planet of detachment, sits in your {_hen(r.house_of('Ketu'))}",
                               f"वैराग्य के ग्रह केतु आपके {_hhi(r.house_of('Ketu'))} में हैं"))
    if r.hscore(12) >= 2:
        spirit_why.append(pair("your 12th house of letting go is strong", "त्याग का आपका द्वादश भाव बली है"))
    if r.house_of(r.lord(9)) == 12:
        spirit_why.append(pair(f"{_pl(r.lord(9), 'en')}, the ruler of your 9th house of faith, sits in the 12th",
                               f"आपके धर्म के नवम भाव के स्वामी {_pl(r.lord(9), 'hi')} द्वादश में हैं"))
    spirit = bool(spirit_why)
    talent = max(SEVEN, key=lambda p: (r.strength(p)[0], r.touches(p, 5)))
    sat_strong, sat_kendra = r.strength("Saturn")[0] >= 1, r.house_of("Saturn") in KENDRA
    resp = sat_strong or sat_kendra
    resp_why = (pair("Saturn, the planet of duty, is strong by sign", "कर्तव्य के ग्रह शनि राशि से बली हैं") if sat_strong
                else pair(f"Saturn, the planet of duty, sits in a pillar house, your {_hen(r.house_of('Saturn'))}",
                          f"कर्तव्य के ग्रह शनि केन्द्र भाव, आपके {_hhi(r.house_of('Saturn'))} में हैं"))
    from ..interpret.compose import _state_plain
    from ..interpret.judge import strength_state
    merc = (_state_plain(strength_state(r, "Mercury"), "en"), _state_plain(strength_state(r, "Mercury"), "hi"))
    items = [
        ("appearance", pair("Appearance and build", "रूप और शारीरिक बनावट"),
         pair(f"{_sg(r.asc, 'en')} Lagna: {LAGNA_TRAITS[r.asc][0]}." + (f" {_pls(in1, 'en')} in the Lagna also "
              f"{'colours' if len(in1) == 1 else 'colour'} the looks." if in1 else ""),
              f"{_sg(r.asc, 'hi')} लग्न: {LAGNA_TRAITS[r.asc][1]}।" +
              (f" लग्न में {_pls(in1, 'hi')} भी रूप पर प्रभाव डालते हैं।" if in1 else ""))),
        ("temperament", pair("Temperament and emotions", "स्वभाव और भावनाएँ"),
         pair(f"Moon in {_sg(moon, 'en')}: {MOON_TRAITS[moon][0]}.", f"चन्द्र {_sg(moon, 'hi')} में: {MOON_TRAITS[moon][1]}।")),
        ("intellect", pair("Intelligence and memory", "बुद्धि और स्मरण शक्ति"),
         pair(f"Mercury, the planet of the intellect, is {merc[0]}, and your 5th house of intelligence shows "
              f"{level(r.hscore(5))[1][0]}.",
              f"बुद्धि के ग्रह बुध {merc[1]} हैं, और बुद्धि का आपका पंचम भाव {level(r.hscore(5))[1][1]} दिखाता है।")),
        ("communication", pair("Communication and decisions", "संवाद और निर्णय"),
         pair(f"The 2nd house (speech) shows {level(r.hscore(2))[1][0]}; the 3rd (initiative) {level(r.hscore(3))[1][0]}.",
              f"द्वितीय भाव (वाणी) में {level(r.hscore(2))[1][1]}; तृतीय (पहल) में {level(r.hscore(3))[1][1]}।")),
        ("habits", pair("Habits and behaviour", "आदतें और व्यवहार"),
         pair(f"The Lagna lord {_pl(l1, 'en')} sits in the {_hen(r.house_of(l1))} ({HOUSE_TOPIC[r.house_of(l1)][0]}), "
              f"where much of your energy goes.", f"लग्नेश {_pl(l1, 'hi')} {_hhi(r.house_of(l1))} "
              f"({HOUSE_TOPIC[r.house_of(l1)][1]}) में हैं, जहाँ आपकी अधिक ऊर्जा लगती है।")),
        ("reputation", pair("Social standing and reputation", "सामाजिक प्रतिष्ठा"),
         pair(f"The 10th house and the Sun show {rep[0]}.", f"दशम भाव और सूर्य में {rep[1]}।")),
        ("spiritual", pair("Spiritual inclination", "आध्यात्मिक रुचि"),
         pair(f"A clear spiritual leaning: {_and([w[0] for w in spirit_why[:2]], 'en')}." if spirit else
              "Spiritual interest of the usual kind; it can grow with age.",
              f"स्पष्ट आध्यात्मिक झुकाव: {_and([w[1] for w in spirit_why[:2]], 'hi')}।" if spirit else
              "सामान्य आध्यात्मिक रुचि; आयु के साथ बढ़ सकती है।")),
        ("talents", pair("Talents and interests", "प्रतिभा और रुचियाँ"),
         pair(f"The strongest planet, {_pl(talent, 'en')}, points to {CAREER[talent][0]}.",
              f"सबसे बली ग्रह {_pl(talent, 'hi')}, {CAREER[talent][1]} की ओर संकेत करते हैं।")),
        ("character", pair("Character and responsibility", "चरित्र और उत्तरदायित्व"),
         pair(f"A strong sense of duty: {resp_why[0]}." if resp else "Responsibility grows with experience.",
              f"कर्तव्य की प्रबल भावना: {resp_why[1]}।" if resp else "अनुभव के साथ उत्तरदायित्व बढ़ता है।")),
        ("tendencies", pair("General life tendencies", "जीवन की सामान्य प्रवृत्तियाँ"),
         pair(f"Most planets gather in the {_hen(most)} ({HOUSE_TOPIC[most][0]}), a main stage of life.",
              f"सबसे अधिक ग्रह {_hhi(most)} ({HOUSE_TOPIC[most][1]}) में हैं, जो जीवन का मुख्य क्षेत्र है।")),
    ]
    if r.moon_nak:
        name, pada = r.moon_nak
        g = GANA_WORDS.get(r.gana)
        items.append(("nakshatra", pair("Birth nakshatra and pada", "जन्म नक्षत्र और चरण"),
                      pair(f"{i18n.nakshatra(name, 'en')}, pada {pada}" + (f"; {g[0]}" if g else "") + ".",
                           f"{i18n.nakshatra(name, 'hi')}, चरण {pada}" + (f"; {g[1]}" if g else "") + "।")))
    vara = (r.panchang or {}).get("weekday") or (r.birth.strftime("%A") if r.birth else None)
    vara = vara if vara in VARA_WORDS else (r.birth.strftime("%A") if r.birth else None)
    if vara in VARA_WORDS:
        tithi = (r.panchang or {}).get("paksha_tithi")
        items.append(("panchang", pair("Birth panchang", "जन्म पंचांग"),
                      pair(f"{_cap(VARA_WORDS[vara][0])}" + (f"; tithi {tithi}" if isinstance(tithi, str) else "") + ".",
                           f"{VARA_WORDS[vara][1]}" + (f"; तिथि {i18n.terms(tithi, 'hi')}" if isinstance(tithi, str)
                                                      else "") + "।")))
    return [{"key": k, "title": t, "text": x} for k, t, x in items]


# ================================================================= L. Yogas and doshas, M. Dashas
RANK = {"full": 0, "mixed": 1, "weak": 2}
KIND_ORDER = {"raj": 0, "mahapurusha": 1, "dhana": 2, "chandra": 3, "surya": 3, "other": 4, "challenge": 5}


def _count_words(n, lang):
    from ..interpret.compose import number
    return number(n, lang)


def yogas_summary(r, doshas):
    live = [y for y in r.yogas if y.get("strength") != "cancelled"]
    ranked = sorted(live, key=lambda y: (RANK.get(y.get("strength"), 1), KIND_ORDER.get(y.get("kind"), 4)))
    main = [y for y in ranked if y.get("kind") in ("raj", "mahapurusha", "dhana") and y.get("strength") == "full"][:5]
    minor = [y for y in ranked if y not in main and y.get("kind") != "challenge"]
    hard = [y for y in ranked if y.get("kind") == "challenge"]
    qa = [
        _qa("Which yogas matter most?", "कौन-से योग सबसे महत्वपूर्ण हैं?",
            (f"The most significant: {_and([y['name'][0] for y in main], 'en')}." +
             (f" {_cap(_count_words(len(minor), 'en'))} other{'s are' if len(minor) != 1 else ' is'} milder."
              if minor else "")
             if main else "No major Raj, Mahapurusha or Dhana yoga is fully formed; the chart works through steady "
             "effort."),
            (f"सबसे महत्वपूर्ण: {_and([y['name'][1] for y in main], 'hi')}। अन्य ({len(minor)}) हल्के हैं।" if main else
             "कोई प्रमुख राज, महापुरुष या धन योग पूर्ण रूप से नहीं बनता; कुण्डली निरन्तर प्रयास से फल देती है।")),
        _qa("Which doshas need attention?", "किन दोषों पर ध्यान दें?",
            (f"{_and([d[0] for d in doshas], 'en')}." if doshas else "None of the checked doshas is active."),
            (f"{_and([d[1] for d in doshas], 'hi')}।" if doshas else "जाँचे गए दोषों में से कोई सक्रिय नहीं।")),
    ]
    if hard:
        qa.append(_qa("Any difficult yogas?", "कोई कठिन योग?", f"{_and([y['name'][0] for y in hard], 'en')}: read the "
                      f"details in the Yogas chapter; they describe periods of strain, not fixed outcomes.",
                      f"{_and([y['name'][1] for y in hard], 'hi')}: विवरण योग अध्याय में; ये तनाव के समय बताते हैं, "
                      f"निश्चित परिणाम नहीं।"))
    _tag(qa, {
        "Which yogas matter": ("yogas.main", "yes" if main else "no",
                               {"keys": [y["key"] for y in main], "yoga1": main[0]["name"] if main else None,
                                "n_more": max(0, len(main) - 1),
                                "names": pair(_and([y['name'][0] for y in main], 'en'),
                                              _and([y['name'][1] for y in main], 'hi'))}),
        "Which doshas": ("yogas.doshas", "yes" if doshas else "no",
                         {"names": pair(_and([d[0] for d in doshas], "en"), _and([d[1] for d in doshas], "hi")),
                          "dosha1": doshas[0] if doshas else None, "n_dmore": max(0, len(doshas) - 1)}),
        "Any difficult yogas": ("yogas.hard", "yes", {"names": pair(_and([y['name'][0] for y in hard], 'en'),
                                                                    _and([y['name'][1] for y in hard], 'hi'))}),
    })
    summary = pair(f"Yogas: {len(main)} major" + (f" ({_and([y['name'][0] for y in main[:2]], 'en')})" if main else "")
                   + f"; doshas needing attention: {len(doshas)}.",
                   f"योग: {len(main)} प्रमुख" + (f" ({_and([y['name'][1] for y in main[:2]], 'hi')})" if main else "")
                   + f"; ध्यान योग्य दोष: {len(doshas)}।")
    status = {"full": ("fully formed", "पूर्ण"), "partial": ("partly formed", "आंशिक"), "mixed": ("mixed", "मिश्रित"),
              "weak": ("weak", "दुर्बल"), "cancelled": ("cancelled", "भंग")}
    why = [pair(f"{y['name'][0]}: {status.get(y.get('strength'), (y.get('strength'), ''))[0]}",
                f"{y['name'][1]}: {status.get(y.get('strength'), ('', 'मिश्रित'))[1]}") for y in ranked[:8]]
    return topic("yogas", pair("Yogas, doshas and remedies", "योग, दोष एवं उपाय"), summary, qa, why,
                 [pair("A yoga's name is not a promise; it acts mainly in its planets' dashas. Remedies are traditional "
                       "upayas and do not guarantee an outcome.", "योग का नाम कोई गारंटी नहीं; यह मुख्यतः अपने ग्रहों की "
                       "दशा में फल देता है। उपाय पारम्परिक हैं और परिणाम की गारंटी नहीं देते।")], "classical",
                 reference=[pair("Mahapurusha yogas: BPHS ch. 75. Neechabhanga Raja Yoga: Phaladeepika ch. 7. Other "
                                 "yogas: BPHS, Phaladeepika and Saravali as listed in the Yogas chapter.",
                                 "महापुरुष योग: बृ.पा.हो.शा. अ. 75। नीचभंग राज योग: फलदीपिका अ. 7। अन्य योग: योग अध्याय में "
                                 "दिए बृ.पा.हो.शा., फलदीपिका और सारावली।")])


AREA = {1: pair("self and health", "स्वयं और स्वास्थ्य"), 2: pair("money and family", "धन और कुटुम्ब"),
        3: pair("effort and siblings", "पराक्रम और भाई-बहन"), 4: pair("home and property", "घर और सम्पत्ति"),
        5: pair("children and studies", "सन्तान और विद्या"), 6: pair("competition and service", "प्रतिस्पर्धा और सेवा"),
        7: pair("marriage and partnership", "विवाह और साझेदारी"), 8: pair("change and research", "परिवर्तन और शोध"),
        9: pair("fortune and teachers", "भाग्य और गुरु"), 10: pair("career and status", "करियर और पद"),
        11: pair("income and gains", "आय और लाभ"), 12: pair("expenses and foreign lands", "व्यय और विदेश")}


def _lord_areas(r, p):
    ruled = [h for h in range(1, 13) if r.lord(h) == p]
    sits = r.house_of(p)
    return ruled, sits


def dashas(r, topics):
    md = ad = None
    for block in r.dashas:
        m = block.get("mahadasha") or {}
        if m.get("start_date") and m["start_date"] <= r.now < m["end_date"]:
            md = m
            ad = next((a for a in block.get("antardashas") or [] if a["start_date"] <= r.now < a["end_date"]), None)
    qa = []
    for label, d in (("Mahadasha", md), ("Antardasha", ad)):
        if not d:
            continue
        p = d["planet"]
        ruled, sits = _lord_areas(r, p)
        areas = list(dict.fromkeys(ruled + [sits]))
        yogas = [y for y in r.yogas if p in y.get("planets", []) and y.get("strength") != "cancelled"]
        st = r.strength(p)[1]
        tone = pair("supportive", "सहायक") if r.strength(p)[0] >= 1 else pair("mixed, needing effort", "मिश्रित, परिश्रम अपेक्षित")
        hi_label = "महादशा" if label == "Mahadasha" else "अन्तर्दशा"
        dasha_facts = {"planet": p, "start": d["start_date"], "end": d["end_date"], "areas": areas,
                       "yogas": pair(_and([y['name'][0] for y in yogas[:3]], 'en'),
                                     _and([y['name'][1] for y in yogas[:3]], 'hi')) if yogas else None}
        qa.append(_qa(f"What does the current {_pl(p, 'en')} {label} bring?",
                      f"वर्तमान {_pl(p, 'hi')} {hi_label} क्या लाती है?",
                      f"{_when(d['start_date'], 'en')} - {_when(d['end_date'], 'en')}. It brings forward "
                      f"{'; '.join(AREA[h][0] for h in areas)}" + (" (the houses it rules and occupies)") +
                      f". {_pl(p, 'en')} is {st} here, so the period is {tone[0]}." +
                      (f" It also activates {_and([y['name'][0] for y in yogas[:3]], 'en')}." if yogas else ""),
                      f"{_when(d['start_date'], 'hi')} - {_when(d['end_date'], 'hi')}। यह "
                      f"{'; '.join(AREA[h][1] for h in areas)} को आगे लाती है (जिन भावों के ये स्वामी हैं और जहाँ बैठे हैं)। "
                      f"अतः यह अवधि {tone[1]} है।" +
                      (f" यह {_and([y['name'][1] for y in yogas[:3]], 'hi')} को भी जगाती है।" if yogas else "")))
        qa[-1].update(qid="dashas.md" if label == "Mahadasha" else "dashas.ad",
                      state="good" if r.strength(p)[0] >= 1 else "mixed", facts=dasha_facts)
    table = []
    for t in topics:
        if t["key"] in ("marriage", "career", "business", "property", "rivals") and t["timing"]:
            table.append(pair(f"{t['title'][0]}: {t['timing'][0][0]}", f"{t['title'][1]}: {t['timing'][0][1]}"))
    summary = (pair(f"Now: {_pl(md['planet'], 'en')} Mahadasha" + (f", {_pl(ad['planet'], 'en')} Antardasha" if ad else "")
                    + ".", f"अभी: {_pl(md['planet'], 'hi')} महादशा" + (f", {_pl(ad['planet'], 'hi')} अन्तर्दशा" if ad else "")
                    + "।") if md else pair("Dasha periods are listed in the Dasha chapter.", "दशाएँ दशा अध्याय में दी गई हैं।"))
    return topic("dashas", pair("Mahadasha, Antardasha and key periods", "दशा एवं जीवन के महत्वपूर्ण काल"), summary, qa,
                 [], [pair("Each period is read from the houses its planet rules and occupies and from its strength, "
                           "not a generic text for every chart.", "हर अवधि उसके ग्रह के स्वामित्व वाले और स्थित भावों और "
                           "उसके बल से पढ़ी गई है, हर कुण्डली के लिए एक जैसा पाठ नहीं।")], "tradition", table, [TRAD])


JUDGED = {"marriage": "marriage", "career": "career", "business": "business", "wealth": "wealth",
          "rivals": "rivals", "property": "property", "children": "children", "education": "education",
          "foreign": "foreign", "health": "health"}


def _attach_judgements(r, topics):
    """Each topic gets its judgement (score, label, confidence, ranked factors); its headline gets the varga
    sentence, any reconciliation sentence and the confidence."""
    from ..interpret import reconcile
    by_key = {t["key"]: t for t in topics}
    rec = {"career": [r.job_vs_business()], "business": [r.job_vs_business()], "wealth": [], "marriage": []}
    cw = reconcile.career_vs_wealth(r.judge("career"), r.judge("wealth"))
    if cw:
        rec["wealth"].append(cw)
    mu = reconcile.marriage_vs_upapada(r.judge("marriage"))
    if mu:
        rec["marriage"].append(mu)
    for key, jkey in JUDGED.items():
        t = by_key.get(key)
        if not t:
            continue
        j = r.judge(jkey)
        t["judgement"] = j
        t["reconciliations"] = rec.get(key, [])
        if key in ("career", "business"):        # review A2: the job side of job-vs-business, for the review file
            t["judgement_job_side"] = r.judge("employment")
        en, hi = t["summary"]
        if j["varga_note"]:
            en, hi = f"{en} {j['varga_note'][0]}", f"{hi} {j['varga_note'][1]}"
        for x in t["reconciliations"]:
            if x["pair"] != "job_vs_business" or (key == "career" and
                                                   r.branch("career") in ("job", "job_search", "first_job")):
                en, hi = f"{en} {x['text'][0]}", f"{hi} {x['text'][1]}"
        t["summary"] = (f"{en} Confidence: {j['confidence_words'][0]}.",
                        f"{hi} विश्वसनीयता: {j['confidence_words'][1]}।")


def _window_record(r, w):
    from ..interpret.stages import age_at
    return {"md": w["md"], "ads": list(dict.fromkeys(w["ads"])), "start": w["start"].date().isoformat(),
            "end": w["end"].date().isoformat(), "age_start": round(age_at(r.birth, w["start"]), 1) if r.birth else None,
            "age_end": round(age_at(r.birth, w["end"]), 1) if r.birth else None,
            "score": w.get("score"), "later_stronger": bool(w.get("later_stronger"))}


# ================================================================= everything
def _age_span(a1, a2):
    """An age range for the answers: "35" when both ends fall in the same year of age, else "35-37"."""
    return f"{a1}" if a1 == a2 else f"{a1}-{a2}"


def build(**ctx):
    """{"topics": [...], "personality": [...]} for one chart. ``ctx`` as in Reading(); ``dosha_names`` lists the
    active doshas as (en, hi) for the yoga/dosha summary; ``historical`` drops timing and the dasha topic."""
    _prep_swe()
    dosha_names = ctx.pop("dosha_names", [])
    gate = ctx.pop("gate", True)
    historical = ctx.pop("historical", None)
    r = Reading(**ctx, gate=gate)
    topics = [marriage(r), career(r), business(r), wealth(r), rivals(r), property_(r), children(r), education(r),
              foreign(r), health(r)]
    for t in topics:                       # branch and windows (with ages) for report_metrics and tests
        w = r.windows.get(t["key"])
        if w:
            t["branch"] = w["branch"]
            t["windows"] = [_window_record(r, x) for x in w["kept"]]
            t["windows_raw"] = [_window_record(r, x) for x in w["raw"]]
    _attach_judgements(r, topics)
    topics.append(yogas_summary(r, dosha_names))
    if not historical:
        topics.append(dashas(r, topics))
    else:
        for t in topics:
            t["timing"] = []
            t["qa"] = [q for q in t["qa"] if not q["q"][0].startswith(("When", "Any delay", "When to"))]
    from ..interpret import compose          # phase 4: the long paragraph of every answer, for the PDF
    compose.compose_all(r, topics, historical=bool(historical))
    out = {"topics": topics, "personality": personality(r), "_reading": r}
    from ..interpret import sections         # phase 5: the free page's one-line teaser under each topic
    sections.teasers(r, out)
    return out
