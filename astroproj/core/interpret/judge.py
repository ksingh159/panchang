"""
Judgement layer (docs/engine-upgrade-plan.md, phase 3, revised after the phase 3 review).

One reconciled verdict per topic: a score from -3 to +3, a label (strong / good / mixed / care), a confidence
(high / medium / low), the factors that produced it ranked by weight x value, and two sub-scores:
    promise    how high the result can go (lord dignity and placement, karaka, yogas, varga support)
    stability  how smoothly it comes (occupants, aspects, dusthana links, afflictions; minus a penalty when the
               strongest positive and negative factors are both large)
so a reading can say "high promise, uneven path" instead of collapsing to "mixed". Every weight and value is in
config/weights.json (status provisional until the Phase 6 calibration).

Divisional-chart rule, three cases:
    birth chart positive, varga -1      headline capped at "mixed" unless the birth chart is very strong; "but" sentence
    birth chart not positive, varga -1  agreeing sentence ("the D7 agrees with the birth chart ...")
    birth chart negative, varga +1      mirror sentence ("... is supportive, so difficulties tend to ease with time");
                                        the varga does not lift the headline above "mixed" by this path alone
"""
import json
from functools import lru_cache
from pathlib import Path

CONFIG = Path(__file__).resolve().parent / "config" / "weights.json"

LABEL_WORDS = {"strong": ("strong support", "प्रबल अनुकूलता"), "good": ("good support", "अच्छी अनुकूलता"),
               "mixed": ("mixed indications", "मिश्रित संकेत"), "care": ("a need for patience and effort",
                                                                     "धैर्य और परिश्रम की आवश्यकता")}
SHORT = {"strong": ("strong", "प्रबल"), "good": ("good", "अच्छा"), "mixed": ("mixed", "मिश्रित"),
         "care": ("one that needs patience", "धैर्य माँगने वाला")}
CONFIDENCE_WORDS = {"high": ("high", "उच्च"), "medium": ("medium", "मध्यम"), "low": ("low", "निम्न")}
PROMISE_WORDS = {"high": ("high promise", "ऊँची सम्भावना"), "moderate": ("moderate promise", "मध्यम सम्भावना"),
                 "low": ("modest promise", "सीमित सम्भावना")}
STABILITY_WORDS = {"smooth": ("a smooth path", "सहज मार्ग"), "steady": ("a steady path", "स्थिर मार्ग"),
                   "uneven": ("an uneven path", "उतार-चढ़ाव वाला मार्ग"), "rough": ("a demanding path", "कठिन मार्ग")}
LEVELS = ["low", "medium", "high"]

TOPIC_VARGA = {"marriage": (7, "varga"), "career": (10, "varga"), "children": (5, "varga"), "property": (4, "varga"),
               "wealth": (2, "varga"), "education": (5, "varga_extra")}
VARGA_NAME = {9: ("the marriage chart (Navamsha, D9)", "विवाह की नवमांश कुण्डली (D9)"),
              10: ("the career chart (Dashamsha, D10)", "कर्म की दशमांश कुण्डली (D10)"),
              7: ("the children's chart (Saptamsha, D7)", "सन्तान की सप्तमांश कुण्डली (D7)"),
              4: ("the property chart (Chaturthamsha, D4)", "भूमि-भवन की चतुर्थांश कुण्डली (D4)"),
              2: ("the wealth chart (Hora, D2)", "धन की होरा कुण्डली (D2)"),
              24: ("the learning chart (Siddhamsha, D24)", "विद्या की सिद्धांश कुण्डली (D24)")}
AREA = {"marriage": ("marriage", "विवाह"), "career": ("career", "करियर"), "children": ("children", "सन्तान"),
        "property": ("property", "सम्पत्ति"), "wealth": ("savings", "बचत"), "education": ("studies", "शिक्षा")}
# the subject of the agreeing sentence, with its verb (review A3)
AGREE = {"marriage": ("marriage needs", "विवाह में"), "career": ("career needs", "करियर में"),
         "children": ("matters around children need", "सन्तान सम्बन्धी विषयों में"),
         "property": ("property matters need", "सम्पत्ति के विषयों में"), "wealth": ("savings need", "बचत में"),
         "education": ("studies need", "शिक्षा में")}
# birth chart negative, varga positive: one sentence per topic (review A4)
MIRROR = {
    "marriage": ("so difficulties tend to ease with time and the bond can grow stronger after the early years",
                 "अतः कठिनाइयाँ समय के साथ घटती हैं और आरम्भिक वर्षों के बाद सम्बन्ध और दृढ़ हो सकता है"),
    "career": ("so progress tends to improve with time and steady work pays off in later years",
               "अतः समय के साथ उन्नति होती है और निरन्तर कार्य आगे के वर्षों में फल देता है"),
    "children": ("so matters around children tend to ease with time",
                 "अतः सन्तान सम्बन्धी विषय समय के साथ सहज होते हैं"),
    "property": ("so a home or property tends to come with time and patience",
                 "अतः घर या सम्पत्ति समय और धैर्य के साथ प्राप्त होती है"),
    "wealth": ("so finances tend to steady with time", "अतः समय के साथ आर्थिक स्थिति स्थिर होती है"),
    "education": ("so learning tends to pick up with steady effort", "अतः निरन्तर प्रयास से विद्या आगे बढ़ती है"),
}

FACTOR_TEXT = {
    "d1_7th": (("the 7th house of marriage is well supported", "सप्तम (विवाह) भाव को अच्छा सहारा है"),
               ("the 7th house of marriage is under strain", "सप्तम (विवाह) भाव पर दबाव है")),
    "d1_10th": (("the 10th house of career is well supported", "दशम (कर्म) भाव को अच्छा सहारा है"),
                ("the 10th house of career is under strain", "दशम (कर्म) भाव पर दबाव है")),
    "d1_6th": (("the 6th house of service is well supported", "षष्ठ (सेवा) भाव को अच्छा सहारा है"),
               ("the 6th house of service is weak", "षष्ठ (सेवा) भाव निर्बल है")),
    "d1_7th_trade": (("the 7th house of trade and partners is well supported", "सप्तम (व्यापार) भाव को अच्छा सहारा है"),
                     ("the 7th house of trade and partners is weak", "सप्तम (व्यापार) भाव निर्बल है")),
    "d1_3rd": (("the 3rd house of initiative is strong", "तृतीय (पराक्रम) भाव बली है"),
               ("the 3rd house of initiative is weak", "तृतीय (पराक्रम) भाव निर्बल है")),
    "d1_11th": (("the 11th house of gains is strong", "एकादश (लाभ) भाव बली है"),
                ("the 11th house of gains is weak", "एकादश (लाभ) भाव निर्बल है")),
    "d1_2nd": (("the 2nd house of savings is strong", "द्वितीय (धन) भाव बली है"),
               ("the 2nd house of savings is weak", "द्वितीय (धन) भाव निर्बल है")),
    "d1_5th": (("the 5th house is well supported", "पंचम भाव को अच्छा सहारा है"),
               ("the 5th house is under strain", "पंचम भाव पर दबाव है")),
    "d1_4th": (("the 4th house is well supported", "चतुर्थ भाव को अच्छा सहारा है"),
               ("the 4th house is under strain", "चतुर्थ भाव पर दबाव है")),
    "d1_1st": (("the Lagna is strong", "लग्न बली है"), ("the Lagna is under strain", "लग्न पर दबाव है")),
    "d1_12th": (("the 12th house of foreign lands is active", "द्वादश (विदेश) भाव सक्रिय है"),
                ("the 12th house is under strain", "द्वादश भाव पर दबाव है")),
    "trines": (("the houses of fortune (5th, 9th) help", "भाग्य के भाव (पंचम, नवम) सहायक हैं"),
               ("the houses of fortune (5th, 9th) are weak", "भाग्य के भाव (पंचम, नवम) निर्बल हैं")),
    "raj_yoga": (("a sound Raj Yoga is formed", "सुदृढ़ राज योग बना है"), ("", "")),
    "mahapurusha": (("a Mahapurusha yoga is formed", "महापुरुष योग बना है"), ("", "")),
    "dhana_yoga": (("a Dhana yoga is formed", "धन योग बना है"), ("", "")),
    "harsha_yoga": (("Harsha Yoga is formed", "हर्ष योग बना है"), ("", "")),
    "harsh_in_6th": (("harsh planets in the 6th overcome rivals", "षष्ठ में क्रूर ग्रह शत्रुओं पर विजय देते हैं"), ("", "")),
    "lord6_hidden": (("the 6th lord in a hidden house cancels its own trouble", "षष्ठेश दुःस्थान में अपना कष्ट काटता है"),
                     ("", "")),
    "upapada_2nd": (("", ""), ("harsh planets next to the Upapada", "उपपद से दूसरे स्थान में क्रूर ग्रह")),
    "mangal_dosha": (("", ""), ("an active Mangal Dosha", "सक्रिय मंगल दोष")),
    "mercury_on_10th": (("Mercury is linked with the 10th house", "बुध दशम भाव से जुड़े हैं"), ("", "")),
    "links": (("foreign links in the chart", "कुण्डली में विदेश के सम्बन्ध"), ("", "")),
    "lagna_lord_trade": (("the Lagna lord sits in a house of trade and initiative", "लग्नेश व्यापार और पराक्रम के भाव में"),
                         ("", "")),
    "tenth_lord_in_7": (("the 10th lord sits in the 7th house of trade", "दशमेश सप्तम (व्यापार) भाव में"), ("", "")),
    "lagna_lord_service": (("the Lagna lord sits in the 6th house of service", "लग्नेश षष्ठ (सेवा) भाव में"), ("", "")),
    "tenth_lord_in_6": (("the 10th lord sits in the 6th house of service", "दशमेश षष्ठ (सेवा) भाव में"), ("", "")),
    "lords_6_8": (("the 6th and 8th lords are contained in hidden houses", "षष्ठेश और अष्टमेश दुःस्थान में सीमित हैं"),
                  ("the 6th or 8th lord sits in the Lagna", "षष्ठेश या अष्टमेश लग्न में")),
    "malefic_in_lagna": (("", ""), ("a harsh planet sits in the Lagna without a benefic aspect",
                                    "लग्न में क्रूर ग्रह, बिना शुभ दृष्टि के")),
}
NEUTRAL = {
    "d1_7th": ("the 7th house is neutral (neither strongly supported nor strained)", "सप्तम भाव सामान्य है"),
    "d1_7th_trade": ("the 7th house of trade is neutral", "सप्तम (व्यापार) भाव सामान्य है"),
    "d1_10th": ("the 10th house is neutral (neither strongly supported nor strained)", "दशम भाव सामान्य है"),
    "d1_6th": ("the 6th house is neutral", "षष्ठ भाव सामान्य है"),
    "d1_3rd": ("the 3rd house is neutral", "तृतीय भाव सामान्य है"),
    "d1_11th": ("the 11th house is neutral", "एकादश भाव सामान्य है"),
    "d1_2nd": ("the 2nd house is neutral", "द्वितीय भाव सामान्य है"),
    "d1_5th": ("the 5th house is neutral", "पंचम भाव सामान्य है"),
    "d1_4th": ("the 4th house is neutral", "चतुर्थ भाव सामान्य है"),
    "d1_1st": ("the Lagna is neutral", "लग्न सामान्य है"),
    "d1_12th": ("the 12th house is neutral", "द्वादश भाव सामान्य है"),
    "trines": ("the houses of fortune are neutral", "भाग्य के भाव सामान्य हैं"),
    "raj_yoga": ("no sound Raj Yoga", "कोई सुदृढ़ राज योग नहीं"),
    "mahapurusha": ("no Mahapurusha yoga", "कोई महापुरुष योग नहीं"),
    "dhana_yoga": ("no Dhana yoga is formed", "कोई धन योग नहीं बनता"),
    "harsha_yoga": ("no Harsha Yoga", "हर्ष योग नहीं"),
    "harsh_in_6th": ("no harsh planet in the 6th", "षष्ठ में कोई क्रूर ग्रह नहीं"),
    "lord6_hidden": ("the 6th lord is not in a hidden house", "षष्ठेश दुःस्थान में नहीं"),
    "upapada_2nd": ("no harsh planet next to the Upapada", "उपपद से दूसरे स्थान में कोई क्रूर ग्रह नहीं"),
    "mangal_dosha": ("no active Mangal Dosha", "कोई सक्रिय मंगल दोष नहीं"),
    "mercury_on_10th": ("Mercury is not linked with the 10th house", "बुध दशम भाव से नहीं जुड़े"),
    "links": ("no foreign link of the listed kinds", "सूचीबद्ध प्रकार का कोई विदेश सम्बन्ध नहीं"),
    "lagna_lord_trade": ("the Lagna lord is not in the 3rd, 7th, 10th or 11th", "लग्नेश तीसरे, सातवें, दसवें या ग्यारहवें में नहीं"),
    "tenth_lord_in_7": ("the 10th lord is not in the 7th", "दशमेश सप्तम में नहीं"),
    "lagna_lord_service": ("the Lagna lord is not in the 6th", "लग्नेश षष्ठ में नहीं"),
    "tenth_lord_in_6": ("the 10th lord is not in the 6th", "दशमेश षष्ठ में नहीं"),
    "lords_6_8": ("the 6th and 8th lords are neutral for the body", "षष्ठेश और अष्टमेश शरीर के लिए सामान्य"),
    "malefic_in_lagna": ("no unaided harsh planet in the Lagna", "लग्न में बिना सहारे का कोई क्रूर ग्रह नहीं"),
}
PLANET_FACTOR = {"venus": "Venus", "jupiter_for_bride": "Jupiter", "lord10_strength": None, "sun": "Sun",
                 "lord6_strength": None, "saturn": "Saturn", "mercury": "Mercury", "jupiter": "Jupiter",
                 "lord4_strength": None, "mars": "Mars", "lagna_lord": None, "moon": "Moon"}
# factors read from a planet's sign alone, which do not change when the Lagna sign changes (fix 5)
LAGNA_FREE = {"venus", "jupiter_for_bride", "sun", "saturn", "mercury", "jupiter", "mars", "moon"}
ROLE = {"lord10_strength": 10, "lord6_strength": 6, "lord4_strength": 4, "lagna_lord": 1}
MOOLATRIKONA = {"Sun": (4, 0, 20), "Moon": (1, 4, 30), "Mars": (0, 0, 12), "Mercury": (5, 16, 20),
                "Jupiter": (8, 0, 10), "Venus": (6, 0, 15), "Saturn": (10, 0, 20)}
STRENGTH_LABEL = {"exalted": ("exalted", "उच्च"), "moolatrikona": ("in moolatrikona", "मूलत्रिकोण में"),
                  "own": ("in its own sign", "स्वराशि में"), "friend": ("in a friend's sign", "मित्र राशि में"),
                  "neutral": ("in a neutral sign", "सम राशि में"), "enemy": ("in an enemy's sign", "शत्रु राशि में"),
                  "debilitated": ("debilitated", "नीच"),
                  "debilitated_cancelled": ("debilitated, cancelled by Neecha Bhanga", "नीच, नीचभंग से निरस्त"),
                  # fix 1: a combust planet's label names both states
                  "exalted_combust": ("exalted but combust", "उच्च पर अस्त"),
                  "moolatrikona_combust": ("in moolatrikona but combust", "मूलत्रिकोण में पर अस्त"),
                  "own_combust": ("in its own sign but combust", "स्वराशि में पर अस्त"),
                  "friend_combust": ("in a friend's sign but combust", "मित्र राशि में पर अस्त"),
                  "neutral_combust": ("in a neutral sign and combust", "सम राशि में और अस्त"),
                  "enemy_combust": ("in an enemy's sign and combust", "शत्रु राशि में और अस्त"),
                  "debilitated_combust": ("debilitated and combust", "नीच और अस्त"),
                  "debilitated_cancelled_combust": ("debilitated (cancelled by Neecha Bhanga) and combust",
                                                    "नीच (नीचभंग से निरस्त) और अस्त")}
STRONG_BASE = ("exalted", "moolatrikona", "own")


@lru_cache(maxsize=1)
def weights():
    return json.loads(CONFIG.read_text(encoding="utf-8"))


def _clamp(x, lo=-1.0, hi=1.0):
    return max(lo, min(hi, x))


def _sign(x):
    return (x > 0) - (x < 0)


# ------------------------------------------------------------------ planet strength (review B6, fix 1)
def strength_state(r, p):
    """The sign dignity (exalted / moolatrikona / own / friend / neutral / enemy / debilitated /
    debilitated_cancelled), with "_combust" added when the planet is within its combustion orb of the Sun. Rahu and
    Ketu are 'neutral'."""
    from ..utils.kundali_houses import dignity
    from ..utils.kundali_yogas import SEVEN, neecha_bhanga
    if p not in SEVEN:
        return "neutral"
    s, deg = r.signs[p], r.lons[p] % 30
    base = dignity(p, s)
    mt = MOOLATRIKONA.get(p)
    if mt and s == mt[0] and mt[1] <= deg < mt[2] and base != "exalted":
        base = "moolatrikona"
    if base == "debilitated":
        if not hasattr(r, "_nb"):
            r._nb = {q for y in neecha_bhanga(r.ch) for q in y["planets"]}
        if p in r._nb:
            base = "debilitated_cancelled"
    return base + "_combust" if is_combust(r, p) else base


def is_combust(r, p):
    from ..utils.kundali_yogas import COMBUST
    if p == "Sun" or p not in COMBUST:
        return False
    return abs((r.lons[p] - r.lons["Sun"] + 180) % 360 - 180) < COMBUST[p]


def strength_value(r, p):
    """Fix 1: the value of the combined state; Mercury takes only part of the combustion penalty."""
    v = weights()["planet_strength_values"]
    st = strength_state(r, p)
    if st.endswith("_combust") and p == "Mercury":
        base = v[st[:-len("_combust")]]
        return base + v["mercury_combust_share"] * (v[st] - base)
    return v[st]


def sound(r, p):
    """Not debilitated (unless cancelled), not combust unless strong by sign, not in the 6th/8th/12th."""
    from ..utils.kundali_yogas import DUSTHANA
    st = strength_state(r, p)
    base = st[:-len("_combust")] if st.endswith("_combust") else st
    if base == "debilitated" or (st.endswith("_combust") and base not in STRONG_BASE):
        return False
    return r.house_of(p) not in DUSTHANA


# ------------------------------------------------------------------ factor values
def _house(r, h):
    return r.houses[h - 1] if r.houses else None


def _hf(r, h, half_lord=False):
    """A house factor: the birth-chart value plus its promise and stability parts. ``half_lord`` counts the lord's
    dignity at 50% (review B4: a lord shared by both sides of a comparison)."""
    house = _house(r, h)
    if not house:
        return {"value": 0.0, "promise": 0.0, "stability": 0.0}
    p = house["parts"]
    div = weights()["normalise"]["house_d1_divisor"]
    ld = p["lord_dignity"] * (0.5 if half_lord else 1.0)
    d1 = p["d1"] - (p["lord_dignity"] - ld)
    return {"value": _clamp(d1 / div),
            "promise": _clamp((ld + max(p["lord_place"], 0) + p["karaka"]) / div),
            "stability": _clamp((p["occupants"] + p["aspects"] + min(p["lord_place"], 0)) / div),
            "lord": r.lord(h), "half": half_lord}


def _pf(r, p, half=False):
    return {"value": strength_value(r, p) * (0.5 if half else 1.0), "planet": p, "half": half}


def _flag(v, detail=None):
    return {"value": float(v), "detail": detail}


def _raj_yoga(r):
    """Review B1: a kendra lord and a trikona lord joined by conjunction or exchange, or by mutual aspect with one of
    them in a kendra or trikona, neither debilitated (unless cancelled), combust or in the 6th/8th/12th = 1.0; a
    yogakaraka (one planet ruling a kendra other than the Lagna and a trikona other than the Lagna) counts by itself
    under the same soundness test; formed but not sound = 0.5. A full Mahapurusha yoga also counts 1.0."""
    from ..utils.kundali_yogas import KENDRA, TRIKONA
    found, sound_found = [], []
    for p in {r.lord(h) for h in (4, 7, 10)} & {r.lord(h) for h in (5, 9)}:
        found.append(f"{p} yogakaraka")
        if sound(r, p):
            sound_found.append(f"{p} yogakaraka")
    kendra = {r.lord(h) for h in (1, 4, 7, 10)}
    trikona = {r.lord(h) for h in (1, 5, 9)}
    seen = set()
    for a in sorted(kendra):
        for b in sorted(trikona):
            if a == b or frozenset((a, b)) in seen:
                continue
            seen.add(frozenset((a, b)))
            link = r.ch.link(a, b)
            if not link:
                continue
            found.append(f"{a}-{b} {link}")
            placed = r.house_of(a) in KENDRA | TRIKONA or r.house_of(b) in KENDRA | TRIKONA
            if sound(r, a) and sound(r, b) and (link in ("conj", "exchange") or placed):
                sound_found.append(f"{a}-{b} {link}")
    if sound_found:
        return _flag(1.0, "; ".join(sound_found))
    return _flag(0.5 if found else 0.0, ("formed but not sound: " + "; ".join(found)) if found else None)


def _mahapurusha(r):
    """Fix 2: the Pancha Mahapurusha yogas as their own factor (no longer inside raj_yoga): a full yoga 1.0, one
    weakened by combustion 0.5."""
    full = [y["name"][0] for y in r.yogas if y.get("kind") == "mahapurusha" and y.get("strength") == "full"]
    mixed = [y["name"][0] for y in r.yogas if y.get("kind") == "mahapurusha" and y.get("strength") == "mixed"]
    if full:
        return _flag(1.0, "; ".join(full))
    return _flag(0.5 if mixed else 0.0, ("weakened by combustion: " + "; ".join(mixed)) if mixed else None)


def _dhana(r):
    """Review B3: 1.0 when the 5th or 9th lord takes part (or Lakshmi Yoga); 0.5 when only 2nd/11th lords form it."""
    best, detail = 0.0, None
    trine_lords = {r.lord(5), r.lord(9)}
    for y in r.yogas:
        if y.get("strength") == "cancelled":
            continue
        if y["key"] == "lakshmi":
            best, detail = 1.0, "Lakshmi Yoga"
        elif y["key"] == "dhana":
            v = 1.0 if set(y.get("planets", [])) & trine_lords else 0.5
            if v > best:
                best, detail = v, "Dhana Yoga by " + ", ".join(y.get("planets", []))
    return _flag(best, detail)


def _foreign_links(r):
    """Review B2: independent placement links, listed."""
    l12, l9, l10, l1, l4 = r.lord(12), r.lord(9), r.lord(10), r.lord(1), r.lord(4)
    links = []
    if r.house_of(l12) == 9 or r.house_of(l9) == 12:
        links.append("12th lord in 9th / 9th lord in 12th")
    if r.house_of(l10) == 12 or r.house_of(l12) == 10:
        links.append("10th lord in 12th / 12th lord in 10th")
    if r.house_of("Rahu") in (9, 10, 12):
        links.append(f"Rahu in house {r.house_of('Rahu')}")
    if r.house_of(l1) == 12 or r.house_of(l12) == 1:
        links.append("Lagna lord in 12th / 12th lord in Lagna")
    if r.house_of(l4) == 12:
        links.append("4th lord in 12th")
    return _flag(1.0 if len(links) >= 2 else 0.5 if links else 0.0, "; ".join(links) or None)


def shared_job_business(r):
    """Planets that sit on both sides of job vs business (review B4)."""
    job = {r.lord(6), "Saturn", r.lord(10)}
    if r.house_of(r.lord(1)) == 6:
        job.add(r.lord(1))
    biz = {r.lord(7), r.lord(3), r.lord(11), "Mercury"}
    if r.house_of(r.lord(1)) in (3, 7, 10, 11):
        biz.add(r.lord(1))
    if r.house_of(r.lord(10)) == 7:
        biz.add(r.lord(10))
    return job & biz


def factor_values(r, topic):
    """{factor: {"value": -1..+1, optional "promise"/"stability" parts, "detail"}} for one topic."""
    if topic == "marriage":
        from ..utils.life_questions import NINE, _upapada
        harsh = {"Sun", "Mars", "Saturn", "Rahu", "Ketu"}
        ul2 = (_upapada(r) + 1) % 12
        m = r.mangal or {}
        out = {"d1_7th": _hf(r, 7), "varga_d9": _flag(_sign(_house(r, 7)["parts"]["varga"]) if r.houses else 0),
               "venus": _pf(r, "Venus"),
               "upapada_2nd": _flag(-1.0 if any(r.signs.get(p) == ul2 for p in NINE if p in harsh) else 0.0),
               "mangal_dosha": _flag(0.0 if not m.get("present") or m.get("cancelled") else
                                     -0.5 if m.get("severity") == "low" else -1.0)}
        if r.kind == "bride":
            out["jupiter_for_bride"] = _pf(r, "Jupiter")
        return out
    if topic == "career":
        return {"d1_10th": _hf(r, 10), "varga_d10": _flag(_sign(_house(r, 10)["parts"]["varga"]) if r.houses else 0),
                "lord10_strength": _pf(r, r.lord(10)), "raj_yoga": _raj_yoga(r), "mahapurusha": _mahapurusha(r),
                "sun": _pf(r, "Sun")}
    if topic == "employment":
        shared = shared_job_business(r)
        return {"d1_6th": _hf(r, 6, r.lord(6) in shared), "lord6_strength": _pf(r, r.lord(6), r.lord(6) in shared),
                "saturn": _pf(r, "Saturn", "Saturn" in shared), "d1_10th": _hf(r, 10, r.lord(10) in shared),
                "lagna_lord_service": _flag(1.0 if r.house_of(r.lord(1)) == 6 else 0.0),
                "tenth_lord_in_6": _flag(1.0 if r.house_of(r.lord(10)) == 6 else 0.0)}
    if topic == "business":
        shared = shared_job_business(r)
        return {"d1_7th": _hf(r, 7, r.lord(7) in shared), "d1_3rd": _hf(r, 3, r.lord(3) in shared),
                "mercury": _pf(r, "Mercury", "Mercury" in shared),
                "mercury_on_10th": _flag(1.0 if r.touches("Mercury", 10) else 0.0),
                "d1_11th": _hf(r, 11, r.lord(11) in shared),
                "lagna_lord_trade": _flag(1.0 if r.house_of(r.lord(1)) in (3, 7, 10, 11) else 0.0),
                "tenth_lord_in_7": _flag(1.0 if r.house_of(r.lord(10)) == 7 else 0.0)}
    if topic == "wealth":
        h5, h9 = _hf(r, 5), _hf(r, 9)
        return {"d1_2nd": _hf(r, 2), "d1_11th": _hf(r, 11),
                "varga_d2": _flag(_sign(_house(r, 2)["parts"]["varga"]) if r.houses else 0),
                "dhana_yoga": _dhana(r), "trines": _flag((h5["value"] + h9["value"]) / 2)}
    if topic == "children":
        return {"d1_5th": _hf(r, 5), "varga_d7": _flag(_sign(_house(r, 5)["parts"]["varga"]) if r.houses else 0),
                "jupiter": _pf(r, "Jupiter")}
    if topic == "property":
        return {"d1_4th": _hf(r, 4), "varga_d4": _flag(_sign(_house(r, 4)["parts"]["varga"]) if r.houses else 0),
                "lord4_strength": _pf(r, r.lord(4)), "mars": _pf(r, "Mars"), "venus": _pf(r, "Venus")}
    if topic == "education":
        return {"d1_4th": _hf(r, 4), "d1_5th": _hf(r, 5),
                "varga_d24": _flag(_sign(_house(r, 5)["parts"]["varga_extra"]) if r.houses else 0),
                "mercury": _pf(r, "Mercury"), "jupiter": _pf(r, "Jupiter")}
    if topic == "rivals":
        from ..utils.kundali_yogas import DUSTHANA
        from ..utils.life_questions import HARSH
        return {"harsh_in_6th": _flag(_clamp(sum(1 for p in r.occupants(6) if p in HARSH) / 2)),
                "lord6_hidden": _flag(1.0 if r.house_of(r.lord(6)) in DUSTHANA else 0.0),
                "harsha_yoga": _flag(1.0 if r.yoga("harsha") else 0.0), "mars": _pf(r, "Mars"),
                "saturn": _pf(r, "Saturn")}
    if topic == "health":
        from ..utils.kundali_yogas import DUSTHANA
        def lord_body(h):
            at = r.house_of(r.lord(h))
            return -1.0 if at == 1 else 1.0 if at in DUSTHANA else 0.0
        harsh_in_1 = [p for p in r.occupants(1) if p in ("Sun", "Mars", "Saturn", "Rahu", "Ketu")]
        helped = any(p in r.occupants(1) or p in r.aspecting(1) for p in ("Jupiter", "Venus", "Mercury"))
        return {"d1_1st": _hf(r, 1), "lagna_lord": _pf(r, r.lord(1)), "moon": _pf(r, "Moon"), "sun": _pf(r, "Sun"),
                "lords_6_8": _flag((lord_body(6) + lord_body(8)) / 2),
                "malefic_in_lagna": _flag(-1.0 if harsh_in_1 and not helped else 0.0,
                                          ", ".join(harsh_in_1) if harsh_in_1 else None)}
    if topic == "foreign":
        return {"d1_12th": _hf(r, 12), "links": _foreign_links(r)}
    return {}


def factor_phrase(key, value, r, topic=None):
    """Plain (en, hi) phrase for a factor, positive or negative by its value."""
    from ..pdf import i18n
    if topic == "business" and key == "d1_7th":
        key = "d1_7th_trade"
    if key.startswith("varga_"):
        n = int(key.split("_d")[1])
        name = VARGA_NAME[n]
        return ((f"{name[0]} supports it", f"{name[1]} इसकी पुष्टि करती है") if value > 0 else
                (f"{name[0]} shows it needs more effort", f"{name[1]} अधिक प्रयास की आवश्यकता दिखाती है") if value < 0
                else (f"{name[0]} is neutral", f"{name[1]} तटस्थ है"))
    if key in PLANET_FACTOR:
        p = PLANET_FACTOR[key] or r.lord(ROLE[key])
        role = {10: ("the 10th lord ", "दशमेश "), 6: ("the 6th lord ", "षष्ठेश "), 4: ("the 4th lord ", "चतुर्थेश "),
                1: ("the Lagna lord ", "लग्नेश ")}.get(ROLE.get(key), ("", ""))
        st = STRENGTH_LABEL[strength_state(r, p)]
        return (f"{role[0]}{i18n.planet(p, 'en')} is {st[0]}", f"{role[1]}{i18n.planet(p, 'hi')} {st[1]} हैं")
    if value == 0 and key in NEUTRAL:
        return NEUTRAL[key]
    if key == "raj_yoga" and value < 1:
        return ("a Raj Yoga is formed but held back by the weakness of its planets",
                "राज योग बना है पर ग्रहों की निर्बलता से दबा हुआ है")
    if key == "mahapurusha" and value < 1:
        return ("a Mahapurusha yoga is formed but dimmed by combustion", "महापुरुष योग बना है पर अस्त होने से मन्द है")
    pos, neg = FACTOR_TEXT.get(key, ((key, key), (key, key)))
    phrase = pos if value > 0 else neg
    if (key.startswith("d1_") or key == "trines") and abs(value) < 0.5:     # a small value is only a lean
        phrase = (phrase[0] + " (mildly)", phrase[1] + " (हल्का)")
    return phrase


def stability_label(x):
    """Fix 4: smooth >= 0.25; steady -0.25..0.25 (the text makes no comment on the path); uneven -0.25..-0.75;
    demanding ("rough") below -0.75."""
    b = weights()["shape"]["stability"]
    return "smooth" if x >= b["smooth"] else "steady" if x >= b["steady"] else "uneven" if x >= b["uneven"]         else "rough"


def _label(score):
    b = weights()["labels"]
    return "strong" if score >= b["strong"] else "good" if score >= b["good"] else "mixed" if score > b["mixed"] \
        else "care"


# ------------------------------------------------------------------ confidence helpers (review C1)
def _shifts(r):
    """Lagna movement in degrees for -5 and +5 minutes of birth time: from the chart's own rising speed when the
    caller computed it (kundali_report.lagna_shift), else the average 1.25 degrees."""
    if getattr(r, "asc_shift", None):
        return r.asc_shift
    d = weights()["confidence"]["lagna_degrees_per_5_minutes"]
    return (-d, d)


def lagna_flips(r):
    if r.asc_lon is None:
        return False
    return any(int(((r.asc_lon + d) % 360) // 30) != int(r.asc_lon // 30) for d in _shifts(r))


def _varga_flips(r, topic):
    if topic not in TOPIC_VARGA or r.asc_lon is None or not r.houses:
        return False
    from ..utils import kundali_houses as kh
    h, part = TOPIC_VARGA[topic]
    house = _house(r, h)
    n = house["parts"]["varga_n"] if part == "varga" else house["parts"]["varga_extra_n"]
    base = _sign(house["parts"][part])
    for d in _shifts(r):
        score, _ = kh._varga_check(r.ch, h, r.lord(h), (r.asc_lon + d) % 360, n)
        if _sign(score) != base:
            return True
    return False


# ------------------------------------------------------------------ the judgement
def judge(r, topic):
    W = weights()["topics"][topic]
    values = factor_values(r, topic)
    rows = []
    lflip, vflip = lagna_flips(r), _varga_flips(r, topic)
    for key, f in values.items():
        w, v = W[key]["weight"], f["value"]
        # fix 5: a factor that changes with a +/-5 minute birth-time error counts at half weight - the varga
        # factor when the varga check flips, and every Lagna-dependent factor when the Lagna sign flips
        time_half = (key.startswith("varga_") and (vflip or lflip)) or (lflip and key not in LAGNA_FREE)
        if time_half:
            w *= weights()["confidence"]["time_sensitive_weight"]
        rows.append({"key": key, "weight": w, "value": round(v, 2), "contribution": round(w * v, 2),
                     "text": factor_phrase(key, v, r, topic), "source": W[key]["source"], "axis": W[key]["axis"],
                     "promise": f.get("promise"), "stability": f.get("stability"), "detail": f.get("detail"),
                     "half": f.get("half", False), "time_half": time_half})
    total_w = sum(x["weight"] for x in rows) or 1
    score = 3 * sum(x["contribution"] for x in rows) / total_w
    cap = weights()["varga_cap"]
    varga = next((x for x in rows if x["key"].startswith("varga_")), None)
    primary = {"education": "d1_5th"}.get(topic)
    d1 = next((x for x in rows if x["key"] == primary), None) or next((x for x in rows if x["key"].startswith("d1_")), None)
    d1_label = _label(3 * d1["value"]) if d1 else "mixed"
    d1_positive = d1_label in ("strong", "good")
    capped, case = False, None
    if varga and varga["value"] < 0 and d1_positive and d1["value"] < cap["unless_d1_at_least"]:
        capped, case = score > cap["cap_score"], "but"
        score = min(score, cap["cap_score"])
    elif varga and varga["value"] < 0 and d1_positive:
        case = "but"                                  # very strong birth chart: not capped
    elif varga and varga["value"] < 0:
        case = "agree"
    elif varga and varga["value"] > 0 and d1 and d1["value"] <= cap["mirror_when_d1_at_most"]:   # fix 3
        capped, case = score > cap["cap_score"], "mirror"
        score = min(score, cap["cap_score"])          # a supportive varga eases the D1 problem, it does not erase it
    label = _label(score)
    note = None
    if case and topic in AREA:
        n = int(varga["key"].split("_d")[1])
        name, area = VARGA_NAME[n], AREA[topic]
        cap_name = name[0][:1].upper() + name[0][1:]
        if case == "but" and label in ("strong", "good"):
            note = (f"{cap_name} asks for some patience, but the birth chart's promise for {area[0]} is strong "
                    f"enough to carry it.",
                    f"{name[1]} कुछ धैर्य माँगती है, पर {area[1]} के लिए जन्म कुण्डली का वादा इतना प्रबल है कि वह इसे "
                    f"सँभाल लेता है।")
        elif case == "but":
            note = (f"The birth chart shows {LABEL_WORDS[d1_label][0]} for {area[0]}, but {name[0]} shows it needs "
                    f"more effort, so the overall reading is {SHORT[label][0]} rather than {SHORT[d1_label][0]}.",
                    f"जन्म कुण्डली {area[1]} के लिए {LABEL_WORDS[d1_label][1]} दिखाती है, पर {name[1]} अधिक प्रयास की "
                    f"आवश्यकता दिखाती है, अतः समग्र फल {SHORT[d1_label][1]} के बजाय {SHORT[label][1]} है।")
        elif case == "agree":
            note = (f"{cap_name} agrees with the birth chart: {AGREE[topic][0]} patience and steady effort.",
                    f"{name[1]} जन्म कुण्डली से सहमत है: {AGREE[topic][1]} धैर्य और निरन्तर प्रयास चाहिए।")
        else:
            note = (f"The birth chart shows strain around {area[0]}, but {name[0]} is supportive, "
                    f"{MIRROR[topic][0]}.",
                    f"जन्म कुण्डली {area[1]} के विषय में दबाव दिखाती है, पर {name[1]} सहायक है, {MIRROR[topic][1]}।")
    # promise and stability (review F1)
    sh = weights()["shape"]

    def axis_score(axis):
        num = den = 0.0
        for x in rows:
            if x["axis"] == axis:
                num, den = num + x["weight"] * x["value"], den + x["weight"]
            elif x["axis"] == "split" and x[axis] is not None:
                num, den = num + x["weight"] * x[axis], den + x["weight"]
        return 3 * num / den if den else 0.0
    promise = axis_score("promise")
    stability = axis_score("stability")
    top_pos = max([x["contribution"] for x in rows] + [0])
    top_neg = min([x["contribution"] for x in rows] + [0])
    if top_pos >= sh["spread_threshold"] and top_neg <= -sh["spread_threshold"]:
        stability -= sh["spread_penalty"]
    p_label = "high" if promise >= sh["promise"]["high"] else "moderate" if promise >= sh["promise"]["moderate"] else "low"
    s_label = stability_label(stability)
    # confidence (review C1, C2)
    c = weights()["confidence"]
    level, reasons = 2, []
    pos = sum(x["contribution"] for x in rows if x["contribution"] > 0)
    neg = -sum(x["contribution"] for x in rows if x["contribution"] < 0)
    if pos and neg and min(pos, neg) / max(pos, neg) >= c["disagreement_ratio"]:
        level -= 1
        reasons.append("factors pull both ways")
    if lagna_flips(r):
        level -= 1
        reasons.append("the Lagna sign changes with a 5-minute birth-time error")
    if _varga_flips(r, topic):
        level -= 1
        reasons.append("the varga check changes with a 5-minute birth-time error")
    nonzero = sum(1 for x in rows if x["contribution"] != 0)
    if nonzero < c["min_nonzero_factors_for_high"] and level == 2:
        level = 1
        reasons.append(f"only {nonzero} factor(s) decide it")
    confidence = LEVELS[max(0, level)]
    ranked = sorted(rows, key=lambda x: (-abs(x["contribution"]), -x["weight"]))
    return {"topic": topic, "score": round(score, 2), "label": label, "words": LABEL_WORDS[label],
            "confidence": confidence, "confidence_words": CONFIDENCE_WORDS[confidence],
            "confidence_reasons": reasons, "factors": ranked, "top": ranked[:4], "varga_note": note,
            "varga_case": case, "capped": capped,
            "promise": {"score": round(promise, 2), "label": p_label, "words": PROMISE_WORDS[p_label]},
            "stability": {"score": round(stability, 2), "label": s_label, "words": STABILITY_WORDS[s_label]},
            "shape": ((PROMISE_WORDS[p_label][0], PROMISE_WORDS[p_label][1]) if s_label == "steady" else
                      (f"{PROMISE_WORDS[p_label][0]}, {STABILITY_WORDS[s_label][0]}",
                       f"{PROMISE_WORDS[p_label][1]}, {STABILITY_WORDS[s_label][1]}"))}
