"""
Judgement layer (docs/engine-upgrade-plan.md, phase 3).

One reconciled verdict per topic: a score from -3 to +3, a label (strong / good / mixed / care), a confidence
(high / medium / low) and the factors that produced it, ranked by weight x value. Every weight lives in
config/weights.json and is provisional until the Phase 6 calibration.

The divisional-chart rule: when the topic's varga gives -1, the headline is capped at "mixed" unless the birth
chart (D1) itself is very strong, and a sentence says so ("the birth chart promises ..., but the marriage chart
(D9) shows it needs more effort").
"""
import json
from functools import lru_cache
from pathlib import Path

CONFIG = Path(__file__).resolve().parent / "config" / "weights.json"

LABEL_WORDS = {"strong": ("strong support", "प्रबल समर्थन"), "good": ("good support", "अच्छा समर्थन"),
               "mixed": ("mixed indications", "मिश्रित संकेत"), "care": ("a need for patience and effort",
                                                                     "धैर्य और परिश्रम की आवश्यकता")}
SHORT = {"mixed": ("mixed", "मिश्रित"), "care": ("one that needs patience", "धैर्य माँगने वाला")}
CONFIDENCE_WORDS = {"high": ("high", "उच्च"), "medium": ("medium", "मध्यम"), "low": ("low", "निम्न")}
LEVELS = ["low", "medium", "high"]

# (house, varga) each topic is confirmed in; education uses the extra D24 check of the 5th house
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

# Plain names of the factors, (positive phrase, negative phrase) in both languages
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
                ("the 12th house is quiet", "द्वादश भाव शान्त है")),
    "trines": (("the houses of fortune (5th, 9th) help", "भाग्य के भाव (पंचम, नवम) सहायक हैं"),
               ("the houses of fortune (5th, 9th) are weak", "भाग्य के भाव (पंचम, नवम) निर्बल हैं")),
    "raj_yoga": (("a Raj or Mahapurusha yoga is formed", "राज या महापुरुष योग बना है"), ("", "")),
    "dhana_yoga": (("a Dhana yoga is formed", "धन योग बना है"), ("", "")),
    "harsha_yoga": (("Harsha Yoga is formed", "हर्ष योग बना है"), ("", "")),
    "harsh_in_6th": (("harsh planets in the 6th overcome rivals", "षष्ठ में क्रूर ग्रह शत्रुओं पर विजय देते हैं"), ("", "")),
    "lord6_hidden": (("the 6th lord in a hidden house cancels its own trouble", "षष्ठेश दुःस्थान में अपना कष्ट काटता है"),
                     ("", "")),
    "upapada_2nd": (("", ""), ("harsh planets next to the Upapada", "उपपद से दूसरे स्थान में क्रूर ग्रह")),
    "mangal_dosha": (("", ""), ("an active Mangal Dosha", "सक्रिय मंगल दोष")),
    "mercury_on_10th": (("Mercury is linked with the 10th house", "बुध दशम भाव से जुड़े हैं"), ("", "")),
    "links": (("foreign links in the chart", "कुण्डली में विदेश के सम्बन्ध"), ("few foreign links", "विदेश के सम्बन्ध कम")),
}
# What a factor says when its value is 0 (neither helps nor hurts)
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
    "raj_yoga": ("no Raj or Mahapurusha yoga is fully formed", "कोई राज या महापुरुष योग पूर्ण रूप से नहीं बनता"),
    "dhana_yoga": ("no Dhana yoga is formed", "कोई धन योग नहीं बनता"),
    "harsha_yoga": ("no Harsha Yoga", "हर्ष योग नहीं"),
    "harsh_in_6th": ("no harsh planet in the 6th", "षष्ठ में कोई क्रूर ग्रह नहीं"),
    "lord6_hidden": ("the 6th lord is not in a hidden house", "षष्ठेश दुःस्थान में नहीं"),
    "upapada_2nd": ("no harsh planet next to the Upapada", "उपपद से दूसरे स्थान में कोई क्रूर ग्रह नहीं"),
    "mangal_dosha": ("no active Mangal Dosha", "कोई सक्रिय मंगल दोष नहीं"),
    "mercury_on_10th": ("Mercury is not linked with the 10th house", "बुध दशम भाव से नहीं जुड़े"),
    "links": ("no marked foreign links", "विदेश के विशेष सम्बन्ध नहीं"),
}
PLANET_FACTOR = {"venus": "Venus", "jupiter_for_bride": "Jupiter", "lord10_strength": None, "sun": "Sun",
                 "lord6_strength": None, "saturn": "Saturn", "mercury": "Mercury", "jupiter": "Jupiter",
                 "lord4_strength": None, "mars": "Mars", "lagna_lord": None, "moon": "Moon"}


@lru_cache(maxsize=1)
def weights():
    return json.loads(CONFIG.read_text(encoding="utf-8"))


def _clamp(x, lo=-1.0, hi=1.0):
    return max(lo, min(hi, x))


def _sign(x):
    return (x > 0) - (x < 0)


def _house(r, h):
    return r.houses[h - 1] if r.houses else None


def _d1(r, h):
    house = _house(r, h)
    return _clamp(house["parts"]["d1"] / weights()["normalise"]["house_d1_divisor"]) if house else 0.0


def _pl(r, p):
    return _clamp(r.strength(p)[0] / 2)


def factor_values(r, topic):
    """{factor: value in [-1, +1]} for one topic, from the facts the Reading already holds."""
    if topic == "marriage":
        harsh = {"Sun", "Mars", "Saturn", "Rahu", "Ketu"}
        from ..utils.life_questions import _upapada, NINE
        ul2 = (_upapada(r) + 1) % 12
        out = {"d1_7th": _d1(r, 7), "varga_d9": _sign(_house(r, 7)["parts"]["varga"]) if r.houses else 0,
               "venus": _pl(r, "Venus"),
               "upapada_2nd": -1.0 if any(r.signs.get(p) == ul2 for p in NINE if p in harsh) else 0.0}
        m = r.mangal or {}
        out["mangal_dosha"] = (0.0 if not m.get("present") or m.get("cancelled") else
                               -0.5 if m.get("severity") == "low" else -1.0)
        if r.kind == "bride":
            out["jupiter_for_bride"] = _pl(r, "Jupiter")
        return out
    if topic == "career":
        full = [y for y in r.yogas if y.get("kind") in ("raj", "mahapurusha") and y.get("strength") == "full"]
        return {"d1_10th": _d1(r, 10), "varga_d10": _sign(_house(r, 10)["parts"]["varga"]) if r.houses else 0,
                "lord10_strength": _pl(r, r.lord(10)), "raj_yoga": 1.0 if full else 0.0, "sun": _pl(r, "Sun")}
    if topic == "employment":
        return {"d1_6th": _d1(r, 6), "lord6_strength": _pl(r, r.lord(6)), "saturn": _pl(r, "Saturn"),
                "d1_10th": _d1(r, 10)}
    if topic == "business":
        return {"d1_7th": _d1(r, 7), "d1_3rd": _d1(r, 3), "mercury": _pl(r, "Mercury"),
                "mercury_on_10th": 1.0 if r.touches("Mercury", 10) else 0.0, "d1_11th": _d1(r, 11)}
    if topic == "wealth":
        return {"d1_2nd": _d1(r, 2), "d1_11th": _d1(r, 11),
                "varga_d2": _sign(_house(r, 2)["parts"]["varga"]) if r.houses else 0,
                "dhana_yoga": 1.0 if r.yoga("dhana", "lakshmi") else 0.0, "trines": (_d1(r, 5) + _d1(r, 9)) / 2}
    if topic == "children":
        return {"d1_5th": _d1(r, 5), "varga_d7": _sign(_house(r, 5)["parts"]["varga"]) if r.houses else 0,
                "jupiter": _pl(r, "Jupiter")}
    if topic == "property":
        return {"d1_4th": _d1(r, 4), "varga_d4": _sign(_house(r, 4)["parts"]["varga"]) if r.houses else 0,
                "lord4_strength": _pl(r, r.lord(4)), "mars": _pl(r, "Mars"), "venus": _pl(r, "Venus")}
    if topic == "education":
        return {"d1_4th": _d1(r, 4), "d1_5th": _d1(r, 5),
                "varga_d24": _sign(_house(r, 5)["parts"]["varga_extra"]) if r.houses else 0,
                "mercury": _pl(r, "Mercury"), "jupiter": _pl(r, "Jupiter")}
    if topic == "rivals":
        from ..utils.life_questions import HARSH
        from ..utils.kundali_yogas import DUSTHANA
        return {"harsh_in_6th": _clamp(sum(1 for p in r.occupants(6) if p in HARSH) / 2),
                "lord6_hidden": 1.0 if r.house_of(r.lord(6)) in DUSTHANA else 0.0,
                "harsha_yoga": 1.0 if r.yoga("harsha") else 0.0, "mars": _pl(r, "Mars"), "saturn": _pl(r, "Saturn")}
    if topic == "health":
        return {"d1_1st": _d1(r, 1), "lagna_lord": _pl(r, r.lord(1)), "moon": _pl(r, "Moon"), "sun": _pl(r, "Sun")}
    if topic == "foreign":
        l12, l9 = r.lord(12), r.lord(9)
        links = sum([r.touches(l12, 9) or r.touches(l9, 12), r.touches(r.lord(10), 12),
                     r.house_of("Rahu") in (9, 10, 12), r.house_of(r.lord(1)) == 12 or r.house_of(l12) in (1, 4)])
        return {"d1_12th": _d1(r, 12), "links": _clamp(links / 2)}
    return {}


def factor_phrase(key, value, r, topic=None):
    """Plain (en, hi) phrase for a factor, positive or negative by its value."""
    if topic == "business" and key == "d1_7th":
        key = "d1_7th_trade"
    if key.startswith("varga_"):
        n = int(key.split("_d")[1])
        name = VARGA_NAME[n]
        return ((f"{name[0]} confirms it", f"{name[1]} पुष्टि करती है") if value > 0 else
                (f"{name[0]} shows it needs more effort", f"{name[1]} अधिक प्रयास की आवश्यकता दिखाती है") if value < 0
                else (f"{name[0]} is neutral", f"{name[1]} तटस्थ है"))
    if key in PLANET_FACTOR:
        from ..pdf import i18n
        p = PLANET_FACTOR[key] or {"lord10_strength": r.lord(10), "lord6_strength": r.lord(6),
                                   "lord4_strength": r.lord(4), "lagna_lord": r.lord(1)}[key]
        en, hi = i18n.planet(p, "en"), i18n.planet(p, "hi")
        role = {"lord10_strength": ("the 10th lord ", "दशमेश "), "lord6_strength": ("the 6th lord ", "षष्ठेश "),
                "lord4_strength": ("the 4th lord ", "चतुर्थेश "), "lagna_lord": ("the Lagna lord ", "लग्नेश ")}.get(key, ("", ""))
        return ((f"{role[0]}{en} is strong", f"{role[1]}{hi} बली हैं") if value > 0 else
                (f"{role[0]}{en} is weak", f"{role[1]}{hi} निर्बल हैं") if value < 0 else
                (f"{role[0]}{en} is of average strength", f"{role[1]}{hi} सामान्य बल के हैं"))
    if value == 0 and key in NEUTRAL:
        return NEUTRAL[key]
    pos, neg = FACTOR_TEXT.get(key, ((key, key), (key, key)))
    phrase = pos if value > 0 else neg
    if (key.startswith("d1_") or key == "trines") and abs(value) < 0.5:     # a small value is only a lean
        phrase = (phrase[0] + " (mildly)", phrase[1] + " (हल्का)")
    return phrase


def _label(score):
    b = weights()["labels"]
    return "strong" if score >= b["strong"] else "good" if score >= b["good"] else "mixed" if score > b["mixed"] \
        else "care"


def _varga_flips(r, topic):
    """Would this topic's varga factor change if the birth time were 5 minutes earlier or later?"""
    if topic not in TOPIC_VARGA or r.asc_lon is None or not r.houses:
        return False
    from ..utils import kundali_houses as kh
    h, part = TOPIC_VARGA[topic]
    house = _house(r, h)
    n = house["parts"]["varga_n"] if part == "varga" else house["parts"]["varga_extra_n"]
    base = _sign(house["parts"][part])
    shift = weights()["confidence"]["lagna_degrees_per_5_minutes"]
    for d in (-shift, shift):
        score, _ = kh._varga_check(r.ch, h, r.lord(h), (r.asc_lon + d) % 360, n)
        if _sign(score) != base:
            return True
    return False


def judge(r, topic):
    W = weights()["topics"][topic]
    values = factor_values(r, topic)
    rows = []
    for key, v in values.items():
        w = W[key]["weight"]
        rows.append({"key": key, "weight": w, "value": round(v, 2), "contribution": round(w * v, 2),
                     "text": factor_phrase(key, v, r, topic), "source": W[key]["source"]})
    total_w = sum(x["weight"] for x in rows) or 1
    score = 3 * sum(x["contribution"] for x in rows) / total_w
    note, capped = None, False
    varga = next((x for x in rows if x["key"].startswith("varga_")), None)
    primary = {"education": "d1_5th"}.get(topic)      # the house the topic's varga is checked on
    d1 = next((x for x in rows if x["key"] == primary), None) or next((x for x in rows if x["key"].startswith("d1_")), None)
    cap = weights()["varga_cap"]
    if varga and varga["value"] < 0 and (not d1 or d1["value"] < cap["unless_d1_at_least"]):
        capped = score > cap["cap_score"]
        score = min(score, cap["cap_score"])
    label = _label(score)
    if varga and varga["value"] < 0 and topic in AREA:
        # one sentence that says how the varga changed the headline, matching the final label
        n = int(varga["key"].split("_d")[1])
        name, area = VARGA_NAME[n], AREA[topic]
        d1_words = LABEL_WORDS[_label(3 * d1["value"])] if d1 else LABEL_WORDS["mixed"]
        if label in ("strong", "good"):
            note = (f"{name[0][:1].upper() + name[0][1:]} asks for some patience, but the birth chart's promise for "
                    f"{area[0]} is strong enough to carry it.",
                    f"{name[1]} कुछ धैर्य माँगती है, पर {area[1]} के लिए जन्म कुण्डली का वादा इतना प्रबल है कि वह इसे "
                    f"सँभाल लेता है।")
        else:
            note = (f"The birth chart shows {d1_words[0]} for {area[0]}, but {name[0]} shows it needs more effort, "
                    f"so the overall reading is {SHORT[label][0]} rather than strong.",
                    f"जन्म कुण्डली {area[1]} के लिए {d1_words[1]} दिखाती है, पर {name[1]} अधिक प्रयास की आवश्यकता दिखाती "
                    f"है, अतः समग्र फल प्रबल के बजाय {SHORT[label][1]} है।")
    # confidence
    c = weights()["confidence"]
    level = 2
    reasons = []
    pos = sum(x["contribution"] for x in rows if x["contribution"] > 0)
    neg = -sum(x["contribution"] for x in rows if x["contribution"] < 0)
    if pos and neg and min(pos, neg) / max(pos, neg) >= c["disagreement_ratio"]:
        level -= 1
        reasons.append("factors pull both ways")
    if r.asc_lon is not None and min(r.asc_lon % 30, 30 - r.asc_lon % 30) < c["lagna_edge_degrees"]:
        level -= 1
        reasons.append("Lagna within 1 degree of a sign edge")
    if _varga_flips(r, topic):
        level -= 1
        reasons.append("the varga check changes with a 5-minute birth-time error")
    confidence = LEVELS[max(0, level)]
    ranked = sorted(rows, key=lambda x: (-abs(x["contribution"]), -x["weight"]))   # real contributions first
    return {"topic": topic, "score": round(score, 2), "label": label, "words": LABEL_WORDS[label],
            "confidence": confidence, "confidence_words": CONFIDENCE_WORDS[confidence],
            "confidence_reasons": reasons, "factors": ranked, "top": ranked[:4], "varga_note": note,
            "capped": capped}
