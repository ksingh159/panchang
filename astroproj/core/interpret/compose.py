"""
Narrative layer (docs/engine-upgrade-plan.md, phase 4; restructured after the final PDF review, Nov 2026), in English
and Hindi, written from the judgement layer's decision for that chart. No LLM at report time; every sentence comes
from the reviewed fragment library in ``templates/*.json``.

Each topic has ONE opening paragraph (``opening()``), said once for the whole topic:
    shape     promise + path of the topic ("a moderate promise, though the path is uneven"), with a topic-specific
              consequence. A "smooth" path is capped at "steady" when any answer of the topic reports friction or
              strain, or (marriage) a harsh planet touches the 7th, the Upapada is strained or the Navamsha is weak
    timing    the topic's best sub-period and at most one backup; a health "extra care" window that is also the best
              window of another topic gets a sentence reconciling the two
    remedy    one traditional remedy for the topic, always "no guarantee"
Each question then has a short answer (``paragraph()``, 40-90 words):
    S1  direct answer                     the question's own decision
    S2  its own reason                    a separate sentence; a factor cited once in a topic is not cited again
    S3  the question's "life" line when it has one; "in your favour" only when the answer is still short
    S4  one practical tip                 the question's "do" line
Every sentence carries something of this chart (a planet, a house, a date), which keeps sentences from repeating
word for word across charts, and no sentence repeats inside a topic.

Variants: each frame has 3-4 variants; the choice is ``sha1(chart fingerprint, question id, slot) % n`` so the same
chart always reads the same, and different charts (and different questions in one chart) read differently.

Plain language: at most one technical term per sentence, and a term is always explained in the same sentence
(``TERMS`` below is the glossary the tests use). Health text never uses the word "promise". Remedies never promise
a result. Every cited factor is recorded in ``meta["cited"]`` with its contribution and role, so tests can check
that a reason never cites a factor pointing the wrong way.
"""
import hashlib
import json
import re
from functools import lru_cache
from pathlib import Path

from ..pdf import i18n

TEMPLATES = Path(__file__).resolve().parent / "templates"
MONTHS_HI = ["जनवरी", "फ़रवरी", "मार्च", "अप्रैल", "मई", "जून", "जुलाई", "अगस्त", "सितम्बर", "अक्टूबर", "नवम्बर",
             "दिसम्बर"]
HI_ORD = {1: "प्रथम", 2: "द्वितीय", 3: "तृतीय", 4: "चतुर्थ", 5: "पंचम", 6: "षष्ठ", 7: "सप्तम", 8: "अष्टम", 9: "नवम",
          10: "दशम", 11: "एकादश", 12: "द्वादश"}

# Glossary: technical terms (English) and the plain explanation that must accompany them in the same sentence.
TERMS = {
    "Mahadasha": ["main planetary period"], "Navamsha": ["chart read for marriage"],
    "Dashamsha": ["chart read for career"], "Saptamsha": ["chart read for children"],
    "Chaturthamsha": ["chart read for property"], "Hora": ["chart read for wealth"],
    "Siddhamsha": ["chart read for learning"], "Upapada": ["point read for married life"],
    "Mangal Dosha": ["Mars placed where", "dosha that needs most attention"],
    "Raj Yoga": ["combination for rising", "combination for success"],
    "Dhana Yoga": ["combination for wealth", "combination for success"],
    "Harsha Yoga": ["turns obstacles", "combination for success"], "Lagna": ["rising sign"],
    "Mahapurusha": ["great person"], "Neecha Bhanga": ["weakness is cancelled", "combination for success"],
}

HOUSE_MEANING = {
    1: ("the body and overall vitality", "शरीर और सम्पूर्ण ओज"), 2: ("savings and family", "बचत और कुटुम्ब"),
    3: ("courage and initiative", "साहस और पहल"), 4: ("home, property and peace of mind", "घर, सम्पत्ति और मन की शान्ति"),
    5: ("children, intelligence and studies", "सन्तान, बुद्धि और विद्या"),
    6: ("service, competition and daily work", "सेवा, प्रतिस्पर्धा और दैनिक कार्य"),
    7: ("marriage and partnership", "विवाह और साझेदारी"), 8: ("sudden change and hidden matters", "आकस्मिक परिवर्तन और गुप्त विषय"),
    9: ("fortune, father and teachers", "भाग्य, पिता और गुरु"), 10: ("career and status", "करियर और पद"),
    11: ("income and gains", "आय और लाभ"), 12: ("expenses and foreign lands", "व्यय और विदेश"),
}
STATE_PLAIN = {
    "exalted": ("at its strongest by sign", "राशि से सर्वाधिक बली"),
    "moolatrikona": ("in one of its best signs", "अपनी श्रेष्ठ राशि में"),
    "own": ("in its own sign, where it is at home", "अपनी ही राशि में, जहाँ वह सहज है"),
    "friend": ("in a friendly sign", "मित्र राशि में"), "neutral": ("in a neutral sign", "सम राशि में"),
    "enemy": ("in an unfriendly sign", "शत्रु राशि में"),
    "debilitated": ("at its weakest by sign", "राशि से सबसे निर्बल"),
    "debilitated_cancelled": ("weak by sign, though that weakness is cancelled and it gains strength with time",
                              "राशि से निर्बल, पर वह निर्बलता कट जाती है और समय के साथ बल बढ़ता है"),
}
STRONG_BASE = ("exalted", "moolatrikona", "own", "friend")

# the main house and plain area noun of each topic
TOPIC_HOUSE = {"marriage": 7, "career": 10, "employment": 6, "business": 7, "wealth": 2, "rivals": 6, "property": 4,
               "children": 5, "education": 5, "foreign": 12, "health": 1, "yogas": 1, "dashas": 1}
TOPIC_KARAKA = {"marriage": "Venus", "career": "Sun", "business": "Mercury", "wealth": "Jupiter", "rivals": "Mars",
                "property": "Mars", "children": "Jupiter", "education": "Mercury", "foreign": "Rahu", "health": "Sun",
                "yogas": "Jupiter", "dashas": "Jupiter", "employment": "Saturn"}
# planet factors: (en role, hi role) per topic; None = "the ruler of your Nth house"
PLANET_ROLE = {
    ("marriage", "venus"): ("Venus, the planet of love and marriage", "शुक्र, प्रेम और विवाह के ग्रह,"),
    ("marriage", "jupiter_for_bride"): ("Jupiter, which tradition reads for the husband in a woman's chart",
                                        "गुरु, जिन्हें परम्परा स्त्री की कुण्डली में पति का कारक मानती है,"),
    ("career", "sun"): ("the Sun, the planet of status", "सूर्य, पद और प्रतिष्ठा के ग्रह,"),
    ("employment", "saturn"): ("Saturn, the planet of service and discipline", "शनि, सेवा और अनुशासन के ग्रह,"),
    ("business", "mercury"): ("Mercury, the planet of trade", "बुध, व्यापार के ग्रह,"),
    ("children", "jupiter"): ("Jupiter, the planet of children", "गुरु, सन्तान के ग्रह,"),
    ("property", "mars"): ("Mars, the planet of land", "मंगल, भूमि के ग्रह,"),
    ("property", "venus"): ("Venus, the planet of comforts and vehicles", "शुक्र, सुख और वाहन के ग्रह,"),
    ("education", "mercury"): ("Mercury, the planet of the intellect", "बुध, बुद्धि के ग्रह,"),
    ("education", "jupiter"): ("Jupiter, the planet of wisdom", "गुरु, ज्ञान के ग्रह,"),
    ("rivals", "mars"): ("Mars, the planet of courage", "मंगल, साहस के ग्रह,"),
    ("rivals", "saturn"): ("Saturn, the planet of endurance", "शनि, धैर्य और सहनशक्ति के ग्रह,"),
    ("health", "moon"): ("the Moon, the planet of the mind", "चन्द्र, मन के ग्रह,"),
    ("health", "sun"): ("the Sun, the planet of vitality", "सूर्य, ओज के ग्रह,"),
}
ROLE_HOUSE = {"lord10_strength": 10, "lord6_strength": 6, "lord4_strength": 4, "lagna_lord": 1}
VARGA_PLAIN = {9: ("the Navamsha, the chart read for marriage", "नवमांश, जो विवाह के लिए देखी जाने वाली कुण्डली है,"),
               10: ("the Dashamsha, the chart read for career", "दशमांश, जो करियर के लिए देखी जाने वाली कुण्डली है,"),
               7: ("the Saptamsha, the chart read for children", "सप्तमांश, जो सन्तान के लिए देखी जाने वाली कुण्डली है,"),
               4: ("the Chaturthamsha, the chart read for property", "चतुर्थांश, जो सम्पत्ति के लिए देखी जाने वाली कुण्डली है,"),
               2: ("the Hora, the chart read for wealth", "होरा, जो धन के लिए देखी जाने वाली कुण्डली है,"),
               24: ("the Siddhamsha, the chart read for learning", "सिद्धांश, जो विद्या के लिए देखी जाने वाली कुण्डली है,")}

# which factors (or "house:N") a question's reason is drawn from, in order of relevance
FOCUS = {
    "marriage.when": ["d1_7th", "venus", "varga_d9", "jupiter_for_bride"], "marriage.pace": ["d1_7th", "venus"],
    "marriage.life": ["varga_d9", "d1_7th", "upapada_2nd", "venus"], "marriage.partner": ["house:7"],
    "marriage.strain": ["upapada_2nd", "mangal_dosha", "d1_7th"], "marriage.mangal": ["mangal_dosha", "house:7"],
    "career.fields": ["lord10_strength", "house:10"], "career.when": ["d1_10th", "lord10_strength", "raj_yoga"],
    "career.legacy": ["raj_yoga", "mahapurusha", "d1_10th"], "career.legacy_when": ["d1_10th", "lord10_strength"],
    "career.sector": ["sun", "d1_10th"], "career.stable": ["d1_10th", "varga_d10"],
    "career.promo": ["raj_yoga", "mahapurusha", "lord10_strength", "d1_10th"], "career.abroad": ["house:12", "house:10"],
    "business.kinds": ["mercury", "house:7"], "business.partner": ["d1_7th", "house:7"],
    "business.loss": ["house:2", "d1_11th"], "business.when": ["d1_7th", "mercury", "d1_11th"],
    "wealth.accum": ["d1_2nd", "d1_11th", "dhana_yoga", "varga_d2"], "wealth.income": ["d1_11th"],
    "wealth.sources": ["d1_11th", "trines"], "wealth.sudden": ["house:8", "d1_11th"],
    "wealth.spend": ["house:12", "d1_2nd"],
    "rivals.overcome": ["harsh_in_6th", "lord6_hidden", "harsha_yoga", "mars", "saturn"],
    "rivals.opposition": ["lord6_hidden", "harsh_in_6th", "house:6"], "rivals.exams": ["mars", "harsh_in_6th", "house:5"],
    "rivals.disputes": ["house:6", "mars"], "rivals.workplace": ["house:10", "house:6"],
    "property.own": ["d1_4th", "varga_d4", "lord4_strength"], "property.inherit": ["house:8", "house:4"],
    "property.disputes": ["house:4", "mars"], "property.vehicles": ["venus", "house:4"],
    "children.head": ["d1_5th", "jupiter", "varga_d7"], "children.when": ["d1_5th", "jupiter"],
    "children.delay": ["d1_5th", "varga_d7", "jupiter"], "children.family": ["house:2"],
    "children.parents": ["house:4", "house:9"], "children.duties": ["house:2", "house:4"],
    "education.aptitude": ["d1_5th", "mercury", "jupiter", "varga_d24"], "education.fields": ["mercury", "jupiter"],
    "education.later": ["d1_5th", "d1_4th"], "education.higher": ["house:9", "jupiter"],
    "education.when": ["d1_5th", "d1_4th"], "education.breaks": ["d1_4th", "d1_5th"],
    "education.abroad": ["house:12", "house:9"],
    "foreign.travel": ["links", "d1_12th"], "foreign.work": ["links", "house:10"], "foreign.settle": ["links", "d1_12th"],
    "health.constitution": ["d1_1st", "lagna_lord"], "health.vitality": ["d1_1st", "lagna_lord", "moon", "sun"],
    "health.care": ["lords_6_8", "malefic_in_lagna", "d1_1st"],
    "marriage.love": ["house:5", "d1_7th", "venus"], "marriage.spouse_work": ["house:4", "house:7"],
    "marriage.direction": ["house:7"], "career.jobs": ["d1_10th", "lord10_strength"],
    "career.exams": ["sun", "harsh_in_6th", "d1_10th"],
    "property.when": ["d1_4th", "lord4_strength"], "wealth.when": ["d1_2nd", "d1_11th"],    # owner review 1 Dec
    "rivals.case_when": ["house:11", "mars"], "rivals.settle": ["house:7", "house:6"],
    "rivals.case_area.property": ["house:4", "house:8"], "rivals.case_area.family": ["house:7", "house:2"],
    "rivals.case_area.money": ["house:2", "house:11"], "rivals.case_area.job": ["house:10", "house:6"],
    "rivals.case_area.other": ["house:6"],
}
JUDGED_AS = {"marriage": "marriage", "career": "career", "business": "business", "wealth": "wealth",
             "rivals": "rivals", "property": "property", "children": "children", "education": "education",
             "foreign": "foreign", "health": "health"}
LABEL_GROUP = {"strong": "good+", "good": "good+", "mixed": "mixed", "care": "care"}
MIN_WORDS, MAX_WORDS = 40, 90          # one answer; the topic's shape, timing and remedy are in its opening
# the area noun of a topic when its life-stage branch changes the question (final review 5)
AREA_BY_BRANCH = {("marriage", "family_harmony"): ("family harmony and companionship", "पारिवारिक सामंजस्य और साथ"),
                  ("children", "grandchildren"): ("your children's and grandchildren's progress",
                                                  "आपकी सन्तान और नाती-पोतों की उन्नति"),
                  ("business", "manage"): ("managing what you have built", "अपने बनाए कार्य को सँभालना")}
FRICTION = re.compile(r"\b(friction|strain|strained|testing|tense|tension|demanding|uneven|obstacles?|harsh)\b", re.I)
SMALL = {1: ("one", "एक"), 2: ("two", "दो"), 3: ("three", "तीन"), 4: ("four", "चार"), 5: ("five", "पाँच"),
         6: ("six", "छह"), 7: ("seven", "सात"), 8: ("eight", "आठ"), 9: ("nine", "नौ")}


def number(n, lang):
    """Small counts in words ("one other helpful combination"), larger ones as digits."""
    return SMALL[n][0 if lang == "en" else 1] if n in SMALL else str(n)


@lru_cache(maxsize=None)
def library(name):
    return json.loads((TEMPLATES / f"{name}.json").read_text(encoding="utf-8"))


# ------------------------------------------------------------------ small words
def _ord(n):
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def _house(n, lang):
    return f"{_ord(n)} house" if lang == "en" else f"{HI_ORD[n]} भाव"


def _pl(p, lang):
    name = i18n.planet(p, lang)
    return ("the " + name) if lang == "en" and p in ("Sun", "Moon") else name


def _cap(t):
    return t[:1].upper() + t[1:] if t else t


def _month(d, lang):
    return d.strftime("%b %Y") if lang == "en" else f"{MONTHS_HI[d.month - 1]} {d.year}"


def _join(items, lang):
    items = [i for i in items if i]
    if len(items) <= 1:
        return "".join(items)
    return ", ".join(items[:-1]) + (" and " if lang == "en" else " और ") + items[-1]


def fingerprint(r):
    return f"{r.asc_lon:.3f}|{r.lons.get('Moon', 0):.3f}|{r.birth}" if r.asc_lon is not None else str(r.lons)


def pick(r, qid, slot, options):
    """Deterministic variant: the same chart and question always read the same."""
    if not options:
        return None
    h = int(hashlib.sha1(f"{fingerprint(r)}|{qid}|{slot}".encode()).hexdigest(), 16)
    return options[h % len(options)]


FRAME_CAP, AGE_CAP = 3, 2          # final v2 review 1: per report, any frame or opener 3 times, the age twice


def _opener(frame_en):
    """'In short' for 'In short, yes: {a}', 'Yes' for 'Yes, {a}': the words a reader sees open the sentence."""
    head = re.split(r"[,:]", frame_en.split("{")[0])[0].strip().lower()
    first = head.split()[0] if head else ""
    if first in ("yes", "not"):                         # every "Yes, ..." / "Not ..." opener shares one quota
        return first
    return head if len(head.split()) >= 2 else ""      # "With", "Your" are grammar, not a formula


def pick_fresh(r, qid, slot, options, used, capped=True):
    """pick() by hash of (chart, question, slot), skipping variants already used in this topic and, with
    ``capped``, any variant (or opener, or the age fact) already used FRAME_CAP times in this report. Returns None
    when every variant is used up: the caller then writes the sentence without a frame."""
    if not options:
        return None
    report = r.__dict__.setdefault("_frame_use", {})
    first = pick(r, qid, slot, options)
    start = options.index(first)
    for k in range(len(options)):
        cand = options[(start + k) % len(options)]
        en = cand[0]
        if ("frame:" + en) in used:
            continue
        op = _opener(en)
        if capped and (report.get("frame:" + en, 0) >= FRAME_CAP or (op and report.get("op:" + op, 0) >= FRAME_CAP)
                       or ("{age}" in en and report.get("fact:age", 0) >= AGE_CAP)):
            continue
        used.add("frame:" + en)
        if capped:
            report["frame:" + en] = report.get("frame:" + en, 0) + 1
            if op:
                report["op:" + op] = report.get("op:" + op, 0) + 1
            if "{age}" in en:
                report["fact:age"] = report.get("fact:age", 0) + 1
        return cand
    return None


def fill(text, ctx):
    out = text
    for k, v in ctx.items():
        if isinstance(v, str):
            out = out.replace("{" + k + "}", v)
    out = out.replace("{A}", "")    # guard
    return re.sub(r"\s+([,;:.।])", r"\1", re.sub(r"  +", " ", out)).strip()


# ------------------------------------------------------------------ factor clauses (plain words)
def _state_plain(state, lang):
    i = 0 if lang == "en" else 1
    combust = state.endswith("_combust")
    base = state[:-len("_combust")] if combust else state
    txt = STATE_PLAIN[base][i]
    if combust:
        if base in STRONG_BASE:
            txt += " but too close to the Sun, which dims it" if lang == "en" else " पर सूर्य के बहुत निकट होने से मन्द"
        else:
            txt += " and also too close to the Sun" if lang == "en" else " और सूर्य के बहुत निकट भी"
    return txt


def _verb(lang):
    return "is" if lang == "en" else "हैं"


def planet_clause(r, p, state, role, lang):
    """'Venus, the planet of love and marriage, is in its own sign' / Hindi."""
    st = _state_plain(state, lang)
    if lang == "en":
        role = role.rstrip(",")
        return f"{role}{',' if ', ' in role else ''} is {st}"
    return f"{role} {st} हैं"


def _house_helpers(r, h, positive):
    """The part of a house's score that explains its sign, as (en, hi)."""
    from ..utils import kundali_houses as kh
    from ..interpret.judge import strength_state
    house = r.houses[h - 1]
    p = house["parts"]
    lord = r.lord(h)
    lh = r.house_of(lord)
    order = sorted(("lord_place", "lord_dignity", "occupants", "aspects", "karaka"),
                   key=lambda k: -p[k] if positive else p[k])
    for part in order:
        v = p[part]
        if (positive and v <= 0) or (not positive and v >= 0):
            continue
        L = (_pl(lord, "en"), _pl(lord, "hi"))
        if part == "lord_place":
            if lh == h:
                return (f"its ruler {L[0]} sits in it", f"इसके स्वामी {L[1]} इसी भाव में बैठे हैं")
            if positive:
                kind = ("your rising sign" if lh == 1 else f"a pillar house, your {_ord(lh)}" if lh in (4, 7, 10) else
                        f"a house of fortune, your {_ord(lh)}" if lh in (5, 9) else
                        f"a house of wealth, your {_ord(lh)}" if lh == 2 else
                        f"a house of gains, your {_ord(lh)}" if lh == 11 else
                        f"another difficult house, your {_ord(lh)}, which cancels much of the trouble")
                kind_hi = ("आपके लग्न में" if lh == 1 else f"केन्द्र भाव, आपके {HI_ORD[lh]} में" if lh in (4, 7, 10) else
                           f"भाग्य के भाव, आपके {HI_ORD[lh]} में" if lh in (5, 9) else
                           f"धन के भाव, आपके {HI_ORD[lh]} में" if lh == 2 else
                           f"लाभ के भाव, आपके {HI_ORD[lh]} में" if lh == 11 else
                           f"दूसरे कठिन भाव, आपके {HI_ORD[lh]} में, जिससे कष्ट बहुत कट जाता है")
                return (f"its ruler {L[0]} sits in {kind}", f"इसके स्वामी {L[1]} {kind_hi} बैठे हैं")
            kind = {6: "your 6th house of obstacles", 8: "your 8th house of sudden change",
                    12: "your 12th house of expense and distance"}.get(lh, f"your {_ord(lh)} house")
            kind_hi = {6: "बाधाओं के षष्ठ भाव में", 8: "आकस्मिक परिवर्तन के अष्टम भाव में",
                       12: "व्यय और दूरी के द्वादश भाव में"}.get(lh, f"{HI_ORD[lh]} भाव में")
            return (f"its ruler {L[0]} sits in {kind}", f"इसके स्वामी {L[1]} {kind_hi} बैठे हैं")
        if part == "lord_dignity":
            st = strength_state(r, lord)
            return (f"its ruler {L[0]} is {_state_plain(st, 'en')}", f"इसके स्वामी {L[1]} {_state_plain(st, 'hi')} हैं")
        if part == "occupants":
            occ = [q for q in r.occupants(h) if q != lord]
            gentle = [q for q in occ if q in ("Jupiter", "Venus", "Mercury", "Moon")]
            harsh = [q for q in occ if q not in gentle]
            names = gentle if positive and gentle else harsh if harsh else occ
            if not names:
                continue
            en = _join([_pl(q, "en") for q in names], "en")
            hi = _join([_pl(q, "hi") for q in names], "hi")
            if positive:
                return (f"{en} {'sits' if len(names) == 1 else 'sit'} in it", f"{hi} इसमें बैठे हैं")
            return (f"the harsh {en} {'sits' if len(names) == 1 else 'sit'} in it",
                    f"कठोर स्वभाव के {hi} इसमें बैठे हैं")
        if part == "aspects":
            asp = kh._aspecting(r.ch, h)
            l1 = r.lord(1)
            if positive:
                names = [q for q in asp if q in ("Jupiter", "Venus", "Mercury", "Moon") or q == l1]
                if not names:
                    continue
                return (f"{_join([_pl(q, 'en') for q in names], 'en')} {'casts' if len(names) == 1 else 'cast'} a "
                        f"protective gaze on it",
                        f"{_join([_pl(q, 'hi') for q in names], 'hi')} की रक्षक दृष्टि इस पर है")
            names = [q for q in asp if q in ("Saturn", "Mars") and q not in (lord, l1)]
            if not names:
                continue
            return (f"{_join([_pl(q, 'en') for q in names], 'en')} {'presses' if len(names) == 1 else 'press'} on it "
                    f"by aspect",
                    f"{_join([_pl(q, 'hi') for q in names], 'hi')} की दृष्टि इस पर दबाव डालती है")
        if part == "karaka":
            k = kh.TOPIC[h][1]
            return ((f"{_pl(k, 'en')}, its natural significator, is strong", f"इसके नैसर्गिक कारक {_pl(k, 'hi')} बली हैं")
                    if positive else
                    (f"{_pl(k, 'en')}, its natural significator, is weak", f"इसके नैसर्गिक कारक {_pl(k, 'hi')} निर्बल हैं"))
    return None


def house_clause(r, h, value):
    if not r.houses or value == 0:
        return None
    helper = _house_helpers(r, h, value > 0)
    m = HOUSE_MEANING[h]
    mild = abs(value) < 0.5
    if value > 0:
        head = (f"your {_ord(h)} house of {m[0]} {'has some support' if mild else 'is well supported'}",
                f"आपके {m[1]} के {HI_ORD[h]} भाव को {'कुछ' if mild else 'अच्छा'} सहारा है")
    else:
        head = (f"your {_ord(h)} house of {m[0]} is under {'mild ' if mild else ''}strain",
                f"आपके {m[1]} के {HI_ORD[h]} भाव पर {'हल्का ' if mild else ''}दबाव है")
    if not helper:
        return head
    return (f"{head[0]}, as {helper[0]}", f"{head[1]}, क्योंकि {helper[1]}")


def factor_clause(r, topic, f):
    """(en, hi) plain clause for one judgement factor row, in the direction of its value; None when nothing to say."""
    from .judge import strength_state
    key, v = f["key"], f["value"]
    if v == 0:
        return None
    pos = v > 0
    if key.startswith("d1_"):
        h = {"d1_1st": 1, "d1_2nd": 2, "d1_3rd": 3, "d1_4th": 4, "d1_5th": 5, "d1_6th": 6, "d1_7th": 7,
             "d1_10th": 10, "d1_11th": 11, "d1_12th": 12}[key]
        return house_clause(r, h, v)
    if key.startswith("varga_"):
        n = int(key.split("_d")[1])
        name = VARGA_PLAIN[n]
        from ..utils import varga as _varga
        lord = r.lord({9: 7, 10: 10, 7: 5, 4: 4, 2: 2, 24: 5}[n])
        vs = _varga.varga_sign(r.lons[lord], n)
        where = (f"with {_pl(lord, 'en')} there in {i18n.sign(vs, 'en')}", f"जहाँ {_pl(lord, 'hi')} {i18n.sign(vs, 'hi')} में हैं")
        return ((f"{name[0]}, confirms the birth chart, {where[0]}", f"{name[1]} जन्म कुण्डली की पुष्टि करती है, {where[1]}")
                if pos else
                (f"{name[0]}, shows that this area needs more patience, {where[0]}",
                 f"{name[1]} दिखाती है कि इस क्षेत्र में अधिक धैर्य चाहिए, {where[1]}"))
    if f.get("planet") or key in ROLE_HOUSE or (topic, key) in PLANET_ROLE or key in ("venus", "jupiter", "mars",
                                                                                         "mercury", "saturn", "sun",
                                                                                         "moon", "jupiter_for_bride"):
        if key in ROLE_HOUSE:
            h = ROLE_HOUSE[key]
            p = r.lord(h)
            role = ((f"{_pl(p, 'en')}, the ruler of your rising sign" if h == 1 else
                     f"{_pl(p, 'en')}, the ruler of your {_ord(h)} house of {HOUSE_MEANING[h][0]}"),
                    (f"{_pl(p, 'hi')}, आपके लग्न के स्वामी," if h == 1 else
                     f"{_pl(p, 'hi')}, आपके {HOUSE_MEANING[h][1]} के {HI_ORD[h]} भाव के स्वामी,"))
        else:
            p = {"jupiter_for_bride": "Jupiter"}.get(key, key.capitalize())
            role = PLANET_ROLE.get((topic, key), (_pl(p, "en"), _pl(p, "hi")))
        st = strength_state(r, p)
        return (planet_clause(r, p, st, _cap(role[0]) if False else role[0], "en"), planet_clause(r, p, st, role[1], "hi"))
    lib = library("factors")
    entry = lib.get(key)
    if not entry:
        return None
    side = entry["pos"] if pos else entry.get("neg")
    if not side:
        return None
    if key == "raj_yoga" and v < 1:
        side = entry["half"]
    if key == "dhana_yoga" and v < 1:
        side = entry["half"]
    if key == "links" and v < 1:
        side = entry["half"]
    if key == "mahapurusha":
        names = (f.get("detail") or "").replace("weakened by combustion: ", "")
        first = names.split(";")[0].strip() or "Mahapurusha"
        hi_name = i18n_yoga_hi(first)
        side = entry["pos"] if v >= 1 else entry["half"]
        return (side[0].replace("{name}", first), side[1].replace("{name}", hi_name))
    return tuple(side)


def i18n_yoga_hi(name_en):
    from ..utils.kundali_yogas import INFO
    for key, row in INFO.items():
        if row[0][0] == name_en:
            return row[0][1]
    return name_en


# ------------------------------------------------------------------ choosing what to cite
def _rows(r, topic):
    if topic not in JUDGED_AS:
        return []
    return r.judge(JUDGED_AS[topic])["factors"]


def _focus_items(r, qid, topic):
    """Candidate (key, contribution, clause, planet) for this question: its focus list first, then the topic."""
    rows = {f["key"]: f for f in _rows(r, topic)}
    out = []
    own = qid.startswith("rivals.case_area.")             # a dispute is read from its own houses only
    for item in FOCUS.get(qid, []) + ([] if own else [k for k in rows]):
        if any(o["key"] == item for o in out):
            continue
        if item.startswith("house:"):
            h = int(item.split(":")[1])
            if not r.houses:
                continue
            score = r.hscore(h) if own else r.houses[h - 1]["parts"]["d1"]   # own: the score that set the label
            v = max(-1.0, min(1.0, score / 4))
            c = house_clause(r, h, v)
            if c:
                out.append({"key": item, "contribution": round(v, 2), "clause": c, "planet": r.lord(h)})
        elif item in rows:
            f = rows[item]
            c = factor_clause(r, topic, f)
            if c and f["contribution"] != 0:
                out.append({"key": item, "contribution": f["contribution"], "clause": c, "planet": _factor_planet(r, topic, f)})
    return out


def _factor_planet(r, topic, f):
    key = f["key"]
    if key in ROLE_HOUSE:
        return r.lord(ROLE_HOUSE[key])
    if key in ("venus", "jupiter", "mars", "mercury", "saturn", "sun", "moon"):
        return key.capitalize()
    if key == "jupiter_for_bride":
        return "Jupiter"
    if key.startswith("d1_") or key.startswith("varga_"):
        return r.lord(TOPIC_HOUSE.get(topic, 1)) if key.startswith("varga_") else r.lord(int(re.sub(r"\D", "", key)))
    if key in ("mangal_dosha", "harsh_in_6th"):
        return "Mars"
    if key == "upapada_2nd":
        return "Venus"
    return TOPIC_KARAKA.get(topic, "Jupiter")


# ------------------------------------------------------------------ context
def _window_text(w, lang, r, with_ages=True):
    ads = list(dict.fromkeys(w["ads"]))[:2]           # at most two names keep the sentence readable
    ad = _join([i18n.planet(p, lang) for p in ads], lang)
    many = len(list(dict.fromkeys(w["ads"]))) > 1
    ages = ""
    if with_ages and r.birth and r.age is not None and r.age < 40:
        a1, a2 = int((w["start"] - r.birth).days / 365.25), int((w["end"] - r.birth).days / 365.25)
        span = f"{a1}" if a1 == a2 else f"{a1}-{a2}"         # "about age 35", never "35-35"
        ages = f" (about age {span})" if lang == "en" else f" (लगभग {span} वर्ष की आयु)"
    md = _pl(w["md"], lang)
    if lang == "en":
        span = f"{_month(w['start'], 'en')} to {_month(w['end'], 'en')}{ages}"
        md_bare = md[4:] if md.startswith("the ") else md          # "your Sun Mahadasha", not "your the Sun"
        dasha = f"the {ad} sub-period{'s' if many else ''} of your {md_bare} Mahadasha (main planetary period)"
    else:
        span = f"{_month(w['start'], 'hi')} से {_month(w['end'], 'hi')} तक{ages}"
        dasha = f"आपकी {md} महादशा (मुख्य ग्रह-काल) में {ad} की उप-{'अवधियाँ' if many else 'अवधि'}"
    return span, dasha


def planet_role(r, p, lang):
    """'Mercury rules your 8th and 11th houses' / 'Rahu sits in your 8th house', as (text) in ``lang``."""
    ruled = [h for h in range(1, 13) if r.lord(h) == p]
    if ruled:
        if lang == "en":
            return f"{_pl(p, 'en')} rules your {_join([_ord(h) for h in ruled], 'en')} house{'s' if len(ruled) > 1 else ''}"
        return f"{_pl(p, 'hi')} आपके {_join([HI_ORD[h] for h in ruled], 'hi')} भाव के स्वामी हैं"
    at = r.house_of(p)
    return (f"{_pl(p, 'en')} sits in your {_ord(at)} house" if lang == "en" else
            f"{_pl(p, 'hi')} आपके {HI_ORD[at]} भाव में हैं")


def _years(w):
    return f"{w['start'].year}-{w['end'].year}" if w["start"].year != w["end"].year else str(w["start"].year)


def _current_dasha(r):
    for block in r.dashas:
        m = block.get("mahadasha") or {}
        if m.get("start_date") and m["start_date"] <= r.now < m["end_date"]:
            ad = next((a for a in block.get("antardashas") or [] if a["start_date"] <= r.now < a["end_date"]), None)
            return m, ad
    return None, None


def context(r, topic, q, lang):
    i = 0 if lang == "en" else 1
    lib = library("topics")
    h = TOPIC_HOUSE.get(topic, 1)
    lord = r.lord(h)
    md, ad = _current_dasha(r)
    ctx = {"area": topic_area(r, topic, lang), "house": _house(h, lang),
           "lord": _pl(lord, lang), "lord_house": _house(r.house_of(lord), lang),
           "md": _pl(md["planet"], lang) if md else _pl(lord, lang),
           "md_end": str(md["end_date"].year) if md else str(r.now.year + 5),
           "ad": _pl(ad["planet"], lang) if ad else "", "year": str(r.now.year)}
    ctx["Area"] = _cap(ctx["area"])
    windows = (q.get("facts") or {}).get("windows")
    if windows is None:
        windows = (r.windows.get(topic) or {}).get("kept") or []
    if topic == "dashas":
        windows = []
    ctx["_windows"] = windows
    if windows:
        ctx["w1"], ctx["w1_dasha"] = _window_text(windows[0], lang, r)
        if len(windows) > 1:
            ctx["w2"], ctx["w2_dasha"] = _window_text(windows[1], lang, r)
    for k, v in (q.get("facts") or {}).items():
        if k == "windows":
            continue
        if isinstance(v, tuple) or (isinstance(v, list) and len(v) == 2 and all(isinstance(x, str) for x in v)):
            ctx[k] = v[i]
        elif isinstance(v, str):
            ctx[k] = i18n.planet(v, lang) if v in i18n_planets() else v
        elif hasattr(v, "year") and hasattr(v, "month"):
            ctx[k] = _month(v, lang)
    if topic == "dashas" and md:
        blocks = [b for b in r.dashas if (b.get("mahadasha") or {}).get("planet") == md["planet"]]
        ads = [a for b in blocks for a in (b.get("antardashas") or [])]
        if ad:
            ctx["ad_end"] = _month(ad["end_date"], lang)
            nxt = next((a for a in ads if a["start_date"] >= ad["end_date"]), None)
            if nxt:
                ctx["next_ad"], ctx["next_start"] = _pl(nxt["planet"], lang), _month(nxt["start_date"], lang)
    if windows:
        ctx["w1_start"], ctx["w1_end"] = _month(windows[0]["start"], lang), _month(windows[0]["end"], lang)
    ctx["mars_house"] = _house(r.house_of("Mars"), lang)
    ctx["saturn_house"] = _house(r.house_of("Saturn"), lang)
    for n in range(1, 13):                     # any house's ruler and where it sits, for the questions' "why" lines
        ctx[f"lord{n}"] = _pl(r.lord(n), lang)
        ctx[f"lord{n}_house"] = _house(r.house_of(r.lord(n)), lang)
    ctx["rahu_house"], ctx["venus_house"] = _house(r.house_of("Rahu"), lang), _house(r.house_of("Venus"), lang)
    ctx["lagna_sign"] = i18n.sign(r.asc, lang)
    facts = q.get("facts") or {}
    if facts.get("areas"):
        ctx["areas_txt"] = "; ".join(HOUSE_MEANING[h][i] for h in facts["areas"])
    if facts.get("yoga1"):
        ctx["yoga1"] = facts["yoga1"][i]
        n = facts.get("n_more") or 0
        ctx["more"] = ("" if not n else f", along with {number(n, 'en')} other helpful combination{'s' if n > 1 else ''}"
                       if lang == "en" else f", और साथ में {number(n, 'hi')} अन्य सहायक योग")
    if facts.get("dosha1"):
        ctx["dosha1"] = facts["dosha1"][i]
        n = facts.get("n_dmore") or 0
        ctx["dmore"] = ("" if not n else f", with {number(n, 'en')} more to watch" if lang == "en" else
                        f", और {number(n, 'hi')} अन्य पर भी ध्यान दें")
    from .judge import LABEL_WORDS
    if q.get("state") in LABEL_WORDS:
        ctx["label"] = LABEL_WORDS[q["state"]][i]
    if q.get("facts", {}).get("dt"):
        ctx["dt"] = _month(q["facts"]["dt"], lang)
    return ctx


@lru_cache(maxsize=1)
def i18n_planets():
    return {"Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu"}


# ------------------------------------------------------------------ one paragraph
def _core(qid, state, branch):
    lib = library("questions").get(qid) or {}
    group = LABEL_GROUP.get(state, "")
    for key in (f"{state}@{branch}", f"{group}@{branch}" if group else "", state, group):
        if key and key in lib:
            return lib[key]
    return lib.get("any")


def _polarity(core, r, topic):
    pol = core.get("pol", "L")
    if pol in ("+", "-", "0"):
        return pol
    label = r.judge(JUDGED_AS[topic])["label"] if topic in JUDGED_AS else "mixed"
    return "+" if label in ("strong", "good") else "-"


def topic_area(r, topic, lang, branch=None):
    i = 0 if lang == "en" else 1
    lib = library("topics")
    branch = branch or (r.windows.get(topic) or {}).get("branch") or (r.branch(topic) if topic in JUDGED_AS else "")
    if (topic, branch) in AREA_BY_BRANCH:
        return AREA_BY_BRANCH[(topic, branch)][i]
    return lib["area"].get(topic, lib["area"]["yogas"])[i]


def lord_place(r, lord, lang):
    """What actually holds the house ruler back (final v2 review 3): a weak sign by dignity is named with its sign
    and state; otherwise a 6th, 8th or 12th house placement; otherwise None (no lord-based weakness to name)."""
    from .judge import strength_state
    st = strength_state(r, lord) if lord in ("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn") else ""
    sign = i18n.sign(r.signs[lord], lang)
    L = _pl(lord, lang)
    base = st[:-len("_combust")] if st.endswith("_combust") else st
    if base == "enemy":
        return f"{L} in {sign}, an unfriendly sign for it" if lang == "en" else f"शत्रु राशि {sign} में बैठे {L}"
    if base == "debilitated":
        return f"{L} in {sign}, its weakest sign" if lang == "en" else f"अपनी नीच राशि {sign} में बैठे {L}"
    if st.endswith("_combust") and base not in STRONG_BASE:
        return f"{L} in {sign}, too close to the Sun" if lang == "en" else f"सूर्य के बहुत निकट, {sign} में बैठे {L}"
    h = r.house_of(lord)
    if h in (6, 8, 12):
        return f"{L} in your {_house(h, 'en')}" if lang == "en" else f"{_house(h, 'hi')} में बैठे {L}"
    return None


def _shape_sentence(r, topic, qid, lang, branch="default", cap_smooth=False):
    """The topic's promise and path, with the topic's own consequence, and the path label used. A "smooth" path
    reads "steady" when the topic's answers report friction (``cap_smooth``)."""
    lib = library("topics")
    j = r.judge(JUDGED_AS[topic])
    i = 0 if lang == "en" else 1
    p, s = j["promise"]["label"], j["stability"]["label"]
    if cap_smooth and s == "smooth" and topic != "health":
        s = "steady"
    frames = lib["health_promise" if topic == "health" else "promise"][p]
    head = pick(r, qid, "promise", frames)[i]
    h0 = TOPIC_HOUSE.get(topic, 1)
    place = lord_place(r, r.lord(h0), lang)
    if "{lord_place}" in head and not place:      # no weakness of the ruler to name: the neutral wording
        head = frames[0][i]
    path = pick(r, qid, "path", lib["health_path" if topic == "health" else "path"][s])[i] if s != "steady" else ""
    cons_lib = lib["consequence"].get(f"{topic}@{branch}") or lib["consequence"][topic]
    cons = pick(r, qid, "cons", cons_lib[s])[i]
    h = TOPIC_HOUSE.get(topic, 1)
    lord = r.lord(h)
    area = topic_area(r, topic, lang, branch)
    ctx = {"area": area, "Area": _cap(area), "lord": _pl(lord, lang), "lord_place": place or "",
           "house": _house(h, lang), "lord_house": _house(r.house_of(lord), lang)}
    head = fill(head, ctx)
    joiner = ": " if lang == "en" else "; "
    text = f"{head}{path}{joiner}{cons}"
    return _cap(text) + ("." if lang == "en" else "।"), s


TIMED_TIP = re.compile(r"\b(then|those years|that window|that time|that stretch|before that|those months|in that)\b",
                       re.I)
# questions whose direct answer already names this chart's sign, planets or dates
NO_DETAIL = {"marriage.mangal", "marriage.partner", "marriage.direction", "marriage.spouse_work", "career.fields",
             "business.kinds", "children.parents", "health.constitution", "career.exams", "career.mode",
             "business.suit", "marriage.love"}


def question_house(qid, topic):
    """The house a question's answer is read from: its first house in FOCUS, else the topic's house."""
    for item in FOCUS.get(qid, []):
        m = re.match(r"(?:house:|d1_)(\d+)", item)
        if m:
            return int(m.group(1))
    return TOPIC_HOUSE.get(topic, 1)


def _detail_ctx(r, h, lang):
    i = 0 if lang == "en" else 1
    lord = r.lord(h)
    nth = (lambda n: _ord(n)) if lang == "en" else (lambda n: HI_ORD[n])
    return {"nth": nth(h), "meaning": HOUSE_MEANING[h][i], "lord": _pl(lord, lang),
            "lord_nth": nth(r.house_of(lord)), "sign": i18n.sign(r.sign_of_house(h), lang)}


def _pace_reason(q, lang):
    """marriage.pace: the reason must be the indicator that decided the timing verdict (final review 4)."""
    f = q.get("facts") or {}
    delay, early, state = f.get("delay"), f.get("early"), q.get("state")
    en = lang == "en"
    if state == "delayed" and delay:
        return f"The signs pointing to a later marriage: {delay[0]}" if en else \
            f"देर से विवाह की ओर संकेत करने वाले योग: {delay[1]}"
    if state == "early" and early:
        return f"The signs pointing to an early marriage: {early[0]}" if en else \
            f"जल्दी विवाह की ओर संकेत करने वाले योग: {early[1]}"
    if state == "timely" and delay and early:
        return (f"The signs for delay ({delay[0]}) and for an early marriage ({early[0]}) balance each other" if en
                else f"विलम्ब के संकेत ({delay[1]}) और जल्दी विवाह के संकेत ({early[1]}) एक-दूसरे को सन्तुलित करते हैं")
    if state == "timely" and delay:
        return (f"Only one sign points to delay ({delay[0]}), which is not enough to push marriage late" if en
                else f"विलम्ब का केवल एक संकेत है ({delay[1]}), जो विवाह को देर तक टालने के लिए पर्याप्त नहीं")
    if state == "timely" and early:
        return (f"Only one sign points to an early marriage ({early[0]}), so the usual age is the likelier" if en
                else f"जल्दी विवाह का केवल एक संकेत है ({early[1]}), इसलिए सामान्य आयु अधिक सम्भावित है")
    if state == "timely":
        return ("Neither the usual signs of delay nor those of an early marriage are strong in your chart" if en
                else "आपकी कुण्डली में न विलम्ब के सामान्य संकेत प्रबल हैं, न जल्दी विवाह के")
    return None


def paragraph(r, t, q, used=None):
    """(en, hi) short answer and meta for one question; None when the question has no library entry.
    ``used`` collects the factor keys already cited in this topic, so a reason or an "in your favour" fact is
    said once per topic."""
    qid = q.get("qid")
    if not qid:
        return None
    used = used if used is not None else set()
    topic = qid.split(".")[0]
    branch = t.get("branch") or r.windows.get(topic, {}).get("branch") or "default"
    core = _core(qid, q.get("state"), branch)
    if not core:
        return None
    frames = library("frames")
    meta = {"qid": qid, "state": q.get("state"), "cited": [], "slots": []}
    pol = _polarity(core, r, topic)
    if qid in ("career.mode", "business.suit"):
        items = _jb_items(r)
    elif topic in ("yogas", "dashas"):
        items = _special_items(r, qid, q)
    else:
        items = _focus_items(r, qid, topic)
    reason = None
    if pol in ("+", "-") and qid != "marriage.pace":
        sign = 1 if pol == "+" else -1
        cand = [x for x in items if x["contribution"] * sign > 0 and x["key"] not in used and
                ("clause:" + x["clause"][0]) not in used]
        reason = cand[0] if cand else None
    favour = next((x for x in sorted(items, key=lambda x: -x["contribution"])
                   if x["contribution"] > 0 and x is not reason and x["key"] not in used and
                   ("clause:" + x["clause"][0]) not in used), None)
    weak = next((x for x in sorted(items, key=lambda x: x["contribution"]) if x["contribution"] < 0), None)
    meta_planet = (weak or reason or favour or {}).get("planet") or TOPIC_KARAKA.get(topic, "Jupiter")
    parts, is_when, win_keys, tctxs = {}, False, [], {}
    # one choice of frame per slot for both languages, avoiding variants this topic has already used
    options = [o for o in frames["direct"][core.get("f", "plain")] if o[0] not in ("{A}",)]
    if core.get("f") == "yes" and pol == "-":          # "Yes, the chart supports it" must not open a difficulty
        options = [o for o in options if "supports it" not in o[0]]
    direct_f = pick_fresh(r, qid, "direct", options, used)
    when_f = pick_fresh(r, qid, "reason", frames["when_reason"], used) if core.get("when") else None
    hq = question_house(qid, topic)
    has_ctx_facts = "{" in core["a"][0]
    detail_f = None if (qid in NO_DETAIL or core.get("when") or has_ctx_facts or topic in ("dashas", "yogas")) \
        else pick_fresh(r, qid, "detail", frames["direct_detail"], used)
    md_now, _ = _current_dasha(r)
    living = r.age is not None and r.age < 110
    age_band = living and r.age >= 60 and core.get("do_60")
    do_line = core["do_60"] if age_band else core["do"]
    tip_kind = ("tip_stage" if age_band else "tip_lord" if not living else
                "tip_fact" if (TIMED_TIP.search(do_line[0]) or not md_now) else "tip_time")
    tip_f = pick_fresh(r, qid, "tip", frames[tip_kind], used)
    if tip_f is None and tip_kind == "tip_stage":
        tip_f = pick_fresh(r, qid, "tip", frames["tip_fact"], used)
    reason_f = pick_fresh(r, qid, "reason", frames["reason_pos" if pol == "+" else "reason_neg"], used) \
        if reason else None
    for lang in ("en", "hi"):
        i = 0 if lang == "en" else 1
        ctx = context(r, topic, q, lang)
        sents = []
        # S1: the direct answer
        a = fill(core["a"][i], ctx)
        fam = core.get("f", "plain")
        d = direct_f[i] if direct_f else "{A}"
        direct = d.replace("{A}", _cap(a)).replace("{a}", a)
        dctx = _detail_ctx(r, hq, lang)
        detail = fill(detail_f[i], dctx) if detail_f else ""
        sents.append(_end(_cap(direct), lang))
        # S2: its own reason, as its own sentence (final review 4: no "; since ..." glue)
        wins = ctx.get("_windows") or []
        is_when = core.get("when", False) and bool(wins)
        win_keys = [wins[0].get("key")] if is_when else []
        if is_when:
            wf = when_f[i] if when_f else ("{dasha} carries this area: {ad_role}" if lang == "en" else
                                           "{dasha} इस क्षेत्र को सँभालती है: {ad_role}")
            sents.append(_end(_cap(fill(wf, {"dasha": ctx["w1_dasha"],
                                             "ad_role": planet_role(r, wins[0]["ads"][0], lang)})), lang))
        elif qid == "marriage.pace":
            pr = _pace_reason(q, lang)
            if pr:
                sents.append(_end(pr, lang))
        elif reason:
            rf = reason_f[i] if reason_f else "{c}"          # quota used up: the reason simply stands
            sents.append(_end(_cap(rf.replace("{c}", reason["clause"][i])), lang))
        elif core.get("why"):                  # the rule that decided this answer, when no factor is left to cite
            sents.append(_end(_cap(fill(core["why"][i], ctx)), lang))
        # S3: the question's own daily-life line
        if core.get("life"):
            sents.append(_end(_cap(fill(core["life"][i], ctx)), lang))
        # S4: one practical tip (with the question's own dated fact where it has one)
        do = fill(do_line[i], ctx)
        ctx.pop("_windows", None)
        if topic == "dashas" and qid == "dashas.md" and ctx.get("ad_end"):
            tip = fill(pick(r, qid, "timing", frames["timing_dasha_md"])[i],
                       {"ad": ctx["ad"], "ad_end": ctx["ad_end"], "do": do})
        elif topic == "dashas" and ctx.get("next_ad"):
            tip = fill(pick(r, qid, "timing", frames["timing_dasha_ad"])[i],
                       {"next_ad": ctx["next_ad"], "next_start": ctx["next_start"], "do": do})
        elif qid == "career.exams" and q.get("state") == "yes":
            tip = fill(pick(r, qid, "timing", frames["timing_years"])[i],
                       {"first": ctx["years"].split(",")[0].split(" ")[0], "do": do})
        else:
            tctx = dict(dctx, do=do, md=ctx.get("md", ""), md_end=ctx.get("md_end", ""),
                        age=str(int(r.age)) if r.age is not None else "")
            tctxs[lang] = tctx
            tip = fill(tip_f[i], tctx) if tip_f else do
        parts[lang] = (sents, _end(_cap(tip), lang), ctx, detail)
    def with_detail(sents, detail, lang):
        if not detail:
            return sents
        first = sents[0].rstrip(".।")
        return [first + ", " + detail + ("." if lang == "en" else "।")] + sents[1:]

    count = lambda: len(" ".join(with_detail(parts["en"][0], parts["en"][3], "en") + [parts["en"][1]]).split())
    # over 90 words: drop the question's daily-life line, which mostly restates the reason, then the detail
    if core.get("life") and count() > MAX_WORDS:
        for lang in ("en", "hi"):
            sents, tip, ctx, detail = parts[lang]
            parts[lang] = (sents[:-1], tip, ctx, detail)
    if count() > MAX_WORDS:
        for lang in ("en", "hi"):
            sents, tip, ctx, detail = parts[lang]
            parts[lang] = (sents, tip, ctx, "")
    for lang in ("en", "hi"):
        sents, tip, ctx, detail = parts[lang]
        parts[lang] = (with_detail(sents, detail, lang), tip, ctx)
    if len(" ".join(parts["en"][0] + [parts["en"][1]]).split()) > MAX_WORDS and tctxs:
        short = pick_fresh(r, qid, "tip_short", frames["tip_short"], used)   # a compact frame first
        for lang, i in (("en", 0), ("hi", 1)):
            sents, tip, ctx = parts[lang]
            parts[lang] = (sents, _end(_cap(fill(short[i], tctxs[lang]) if short else tctxs[lang]["do"]), lang), ctx)
    if len(" ".join(parts["en"][0] + [parts["en"][1]]).split()) > MAX_WORDS:
        for lang, i in (("en", 0), ("hi", 1)):
            sents, tip, ctx = parts[lang]
            parts[lang] = (sents, _end(_cap(fill(do_line[i], ctx)), lang), ctx)
    # "in your favour" only when the answer would otherwise be short, and never the same fact twice in a topic
    words = len(" ".join(parts["en"][0] + [parts["en"][1]]).split())
    short = words < MIN_WORDS
    use_favour = favour if short else None
    use_none = short and not favour and "favour_none" not in used and topic != "dashas"
    favour_f = pick_fresh(r, qid, "favour", frames["favour"], used) if use_favour else None
    final = {}
    for lang in ("en", "hi"):
        i = 0 if lang == "en" else 1
        sents, tip, ctx = parts[lang]
        if use_favour:
            ff = favour_f[i] if favour_f else ("It also helps that {c}" if lang == "en" else "यह भी सहायक है कि {c}")
            sents = sents + [_end(_cap(ff.replace("{c}", use_favour["clause"][i])), lang)]
        elif use_none:
            sents = sents + [_end(_cap(fill(pick(r, qid, "favour", frames["favour_none"])[i], ctx)), lang)]
        final[lang] = " ".join(sents + [tip])
    if use_none:
        used.add("favour_none")
    # still under 40 words: one plain fact about the question's house, before the tip
    if len(final["en"].split()) < MIN_WORDS and topic not in ("dashas",):
        hf = pick_fresh(r, qid, "house_fact", frames["house_fact"], used)
        if hf:
            for lang, i in (("en", 0), ("hi", 1)):
                sents, tip, ctx = parts[lang]
                extra = []
                if use_favour:
                    extra = [_end(_cap(favour_f[i].replace("{c}", use_favour["clause"][i]) if favour_f else
                                       use_favour["clause"][i]), lang)]
                elif use_none:
                    extra = [_end(_cap(fill(pick(r, qid, "favour", frames["favour_none"])[i], ctx)), lang)]
                fact = _end(_cap(fill(hf[i], _detail_ctx(r, hq, lang))), lang)
                final[lang] = " ".join(sents + extra + [fact, tip])
    cited_reason = None if is_when or qid == "marriage.pace" else reason
    for x in (cited_reason, use_favour):
        if x:
            used.add(x["key"])
            used.add("clause:" + x["clause"][0])
    meta["cited"] = [dict(key=x["key"], contribution=x["contribution"], role=role)
                     for x, role in ((cited_reason, "strength" if pol == "+" else "weakness"), (use_favour, "strength"))
                     if x]
    meta["remedy_planet"] = meta_planet
    meta["window_keys"] = win_keys
    return (final["en"], final["hi"]), meta


# ------------------------------------------------------------------ the topic's opening paragraph
def _afflicted(r, topic, t):
    """True when a "smooth" path would contradict the topic's own answers (final review 4)."""
    text = " ".join(q["para"][0] for q in t["qa"] if q.get("para"))
    if FRICTION.search(text):
        return True
    if topic == "marriage":
        if any(p in ("Mars", "Saturn", "Rahu", "Ketu", "Sun") for p in r.occupants(7)) or \
                any(p in ("Mars", "Saturn") for p in r.aspecting(7)):
            return True
        f = {x["key"]: x for x in r.judge("marriage")["factors"]}
        if (f.get("varga_d9") or {}).get("value", 0) < 0 or (f.get("upapada_2nd") or {}).get("value", 0) < 0:
            return True
    return False


def health_keys(r):
    """Keys of the health "extra care" windows."""
    return {w.get("key") for w in (r.windows.get("health") or {}).get("kept") or []}


def _main_keys(r):
    """{window key: topic} of every other topic's best window."""
    out = {}
    for topic, w in r.windows.items():
        if topic != "health" and w.get("kept"):
            out.setdefault(w["kept"][0].get("key"), topic)
    return out


def _shared_before(r, topic, key):
    """How many topics earlier in the report have the same best window (health excluded)."""
    n = 0
    for other, w in r.windows.items():
        if other == topic:
            break
        if other != "health" and w.get("kept") and w["kept"][0].get("key") == key:
            n += 1
    return n


def opening(r, t, historical=False):
    """(en, hi): the topic's shape, best window (+ one backup) and its one remedy, said once (final review 3)."""
    from collections import Counter
    topic = t["key"]
    paras = [q for q in t["qa"] if q.get("para")]
    if not paras:
        return None
    planets = Counter((q.get("para_meta") or {}).get("remedy_planet") for q in paras)
    planets.pop(None, None)
    fallback = [(TOPIC_KARAKA.get(topic, "Jupiter"), 0)]
    planet = (planets.most_common(1) or fallback)[0][0]
    if topic == "dashas":
        md, _ = _current_dasha(r)
        planet = md["planet"] if md else planet
    frames = library("frames")
    qid = f"{topic}.open"
    branch = t.get("branch") or (r.windows.get(topic) or {}).get("branch") or "default"
    windows = [] if historical else ((r.windows.get(topic) or {}).get("kept") or [])
    meta = {"path": None, "windows": [w.get("key") for w in windows], "remedy_planet": planet}
    capped = topic in JUDGED_AS and _afflicted(r, topic, t)
    health = health_keys(r) if topic != "health" else set()
    others = _main_keys(r) if topic == "health" else {}
    out = {}
    for lang in ("en", "hi"):
        i = 0 if lang == "en" else 1
        sents = []
        if topic in JUDGED_AS:
            shape, path = _shape_sentence(r, topic, qid, lang, branch=branch, cap_smooth=capped)
            meta["path"] = path
            sents.append(shape)
            area = topic_area(r, topic, lang, branch)
            kind = "health" if topic == "health" else "main"
            if windows:
                w1, d1 = _window_text(windows[0], lang, r)
                later = windows[0].get("later_stronger") and len(windows) > 1
                shared = kind == "main" and _shared_before(r, topic, windows[0].get("key")) >= 2
                if later:          # final release fix 2: name both, the later one as the strongest
                    _, d2 = _window_text(windows[1], lang, r)
                    sents.append(_end(_cap(fill(pick(r, qid, "open", frames[f"open_{kind}_later"])[i],
                                                {"years1": _years(windows[0]), "dasha1": d1, "area": area,
                                                 "years2": _years(windows[1]), "dasha2": d2})), lang))
                else:
                    sents.append(_end(_cap(fill(pick(r, qid, "open", frames["open_main_shared" if shared else
                                                                             f"open_{kind}"])[i],
                                                {"win": w1, "dasha": d1, "area": area})), lang))
                # the reconciling sentence follows the main window it is about, before any backup
                if topic == "health" and windows[0].get("key") in others:
                    sents.append(_end(_cap(fill(pick(r, qid, "reconcile", frames["reconcile_from_health"])[i],
                                                {"area": topic_area(r, others[windows[0]["key"]], lang),
                                                 "years": _years(windows[0])})), lang))
                elif windows[0].get("key") in health:
                    sents.append(_end(_cap(fill(pick(r, qid, "reconcile", frames["reconcile_with_health"])[i],
                                                {"years": _years(windows[0])})), lang))
                if len(windows) > 1 and not later:
                    w2, d2 = _window_text(windows[1], lang, r)
                    sents.append(_end(_cap(fill(pick(r, qid, "backup", frames[f"open_{kind}_backup"])[i],
                                                {"win": w2, "dasha": d2, "area": area})), lang))
            elif not historical:
                sents.append(_end(_cap(fill(pick(r, qid, "none", frames[f"open_{kind}_none"])[i], {"area": area})),
                                  lang))
        sents.append(_end(_cap(remedy_sentence(r, qid, planet, lang)), lang))
        out[lang] = " ".join(sents)
    return (out["en"], out["hi"]), meta


def _end(text, lang):
    text = text.rstrip(" ;,")
    if lang == "en":
        return text if text.endswith((".", "!", "?")) else text + "."
    return text if text.endswith(("।", "?", "!")) else text + "।"


def _fit(sents, lang):
    """Keep the paragraph within 80-150 words (English counts decide; Hindi follows the same slots)."""
    text = " ".join(sents)
    if len(text.split()) > MAX_WORDS and len(sents) >= 5:
        sents = sents[:2] + sents[3:]                    # drop "in your favour" first
        text = " ".join(sents)
    return text


def remedy_sentence(r, qid, planet, lang, compact=False):
    i = 0 if lang == "en" else 1
    rem = pick(r, qid, "remedy_item", library("remedies")[planet])[i]
    frame = pick(r, qid, "remedy", library("frames")["remedy_compact" if compact else "remedy"])[i]
    ruled = [h for h in range(1, 13) if r.lord(h) == planet]
    at = r.house_of(planet)
    if ruled:
        hs_en = _join([_ord(h) for h in ruled], "en") + (" houses" if len(ruled) > 1 else " house")
        hs_hi = _join([HI_ORD[h] for h in ruled], "hi") + " भाव"
        role = (f"rules your {hs_en} and sits in your {_ord(at)}" if lang == "en" else
                f"आपके {hs_hi} के स्वामी हैं और {HI_ORD[at]} भाव में बैठे हैं")
    else:
        role = (f"sits in your {_ord(at)} house of {HOUSE_MEANING[at][0]}" if lang == "en" else
                f"आपके {HOUSE_MEANING[at][1]} के {HI_ORD[at]} भाव में बैठे हैं")
    return fill(frame, {"planet": _pl(planet, lang), "role": role, "rem": rem})


# ------------------------------------------------------------------ job vs business, yogas, dashas
def _jb_items(r):
    """Factors cited by the job-vs-business reconciliation, as clause items (strength or weakness by sign)."""
    jb = r.job_vs_business()
    sides = {"job": ("employment", r.judge("employment")), "business": ("business", r.judge("business"))}
    out = []
    for c in jb.get("cited", []):
        topic, j = sides[c["side"]]
        f = next((x for x in j["factors"] if x["key"] == c["key"]), None)
        if not f:
            continue
        clause = factor_clause(r, topic, f)
        if clause:
            out.append({"key": f"{c['side']}:{f['key']}", "contribution": f["contribution"], "clause": clause,
                        "planet": _factor_planet(r, topic, f)})
    for topic, j in sides.values():         # the rest of both sides, for "in your favour"
        for f in j["factors"]:
            k = f"{'job' if topic == 'employment' else 'business'}:{f['key']}"
            if f["contribution"] and not any(o["key"] == k for o in out):
                clause = factor_clause(r, topic, f)
                if clause:
                    out.append({"key": k, "contribution": f["contribution"], "clause": clause,
                                "planet": _factor_planet(r, topic, f)})
    return out


def _special_items(r, qid, q):
    from .judge import strength_state, strength_value
    facts = q.get("facts") or {}
    out = []
    if qid.startswith("dashas."):
        p = facts.get("planet")
        if p:
            st = strength_state(r, p)
            v = strength_value(r, p)
            role = (_pl(p, "en"), _pl(p, "hi"))
            clause = (planet_clause(r, p, st, f"{role[0]}, the planet of this period,", "en"),
                      planet_clause(r, p, st, f"इस अवधि के ग्रह {role[1]}", "hi"))
            out.append({"key": f"planet:{p}", "contribution": v if v else (0.25 if q.get("state") == "good" else -0.25),
                        "clause": clause, "planet": p})
    if qid == "yogas.main":
        kinds = library("factors")["yoga_kind"]
        from ..utils.kundali_yogas import INFO
        for k in facts.get("keys", [])[:2]:
            kind = INFO.get(k, (None, "other"))[1]
            txt = library("factors")["yoga_key"].get(k) or kinds.get(kind) or kinds["other"]
            nm = INFO[k][0] if k in INFO else (k, k)
            out.append({"key": f"yoga:{k}", "contribution": 1.0,
                        "clause": (txt[0].replace("{name}", nm[0]), txt[1].replace("{name}", nm[1])),
                        "planet": next((y["planets"][0] for y in r.yogas if y["key"] == k and y.get("planets")),
                                       "Jupiter")})
    # the Lagna lord's strength as a general support or weakness
    l1 = r.lord(1)
    st = strength_state(r, l1)
    v = strength_value(r, l1)
    if v:
        out.append({"key": "lagna_lord", "contribution": v, "planet": l1,
                    "clause": (planet_clause(r, l1, st, f"{_pl(l1, 'en')}, the ruler of your rising sign,", "en"),
                               planet_clause(r, l1, st, f"आपके लग्न के स्वामी {_pl(l1, 'hi')}", "hi"))})
    return out


# ------------------------------------------------------------------ all answers
def shorten_houses(text, lang, seen):
    """'your 7th house of marriage and partnership' -> 'your 7th house' once the topic has named it in full."""
    for n in range(1, 13):
        if lang == "en":
            fulls, short = [f"{_ord(n)} house of {HOUSE_MEANING[n][0]}"], f"{_ord(n)} house"
        else:
            fulls = [f"{HOUSE_MEANING[n][1]} के {HI_ORD[n]} भाव", f"{HOUSE_MEANING[n][1]} का {HI_ORD[n]} भाव"]
            short = f"{HI_ORD[n]} भाव"
        for full in fulls:
            k = text.find(full)
            if k < 0:
                continue
            if n in seen:
                text = text.replace(full, short)
            else:
                seen.add(n)
                text = text[:k + len(full)] + text[k + len(full):].replace(full, short)
    return text


def compose_all(r, topics, historical=False):
    """Adds ``para`` (en, hi) and ``para_meta`` to every answer that has a library entry, and each topic's
    ``opening`` (en, hi) with ``opening_meta``."""
    for t in topics:
        used = set()
        for q in t["qa"]:
            res = paragraph(r, t, q, used)
            if res:
                q["para"], q["para_meta"] = res
        res = opening(r, t, historical=historical)
        if res:
            t["opening"], t["opening_meta"] = res
        for i, lang in ((0, "en"), (1, "hi")):        # in reading order: the opening, then the answers
            seen = set()
            if t.get("opening"):
                o = list(t["opening"]); o[i] = shorten_houses(o[i], lang, seen); t["opening"] = tuple(o)
            for q in t["qa"]:
                if q.get("para"):
                    pa = list(q["para"]); pa[i] = shorten_houses(pa[i], lang, seen); q["para"] = tuple(pa)
        _lengthen_short(r, t, used)
        for q in t["qa"]:
            if q.get("para"):
                q["para"] = (tidy_en(q["para"][0]), q["para"][1])
            if q.get("para") and q.get("qid") in CASE_7TH_QIDS:
                q["para"] = _case_7th(q["para"])
        if t.get("opening"):
            t["opening"] = (tidy_en(t["opening"][0]), t["opening"][1])
    return topics


# In a dispute the 7th house is read as agreements and open opponents, not as marriage (except a family case).
CASE_7TH_QIDS = {"rivals.case_when", "rivals.settle"}
CASE_7TH = (("house of marriage and partnership", "house of agreements and open opponents"),
            ("विवाह और साझेदारी के सप्तम", "समझौतों और प्रत्यक्ष विरोधियों के सप्तम"),
            ("विवाह और साझेदारी का सप्तम", "समझौतों और प्रत्यक्ष विरोधियों का सप्तम"))


def _case_7th(para):
    en, hi = para
    for old, new in CASE_7TH:
        en, hi = en.replace(old, new), hi.replace(old, new)
    return en, hi


def tidy_en(text):
    """'the the Sun period', 'your the Moon period' -> 'the Sun period', 'your Moon period' (planet names carry
    their own article, so a frame's article doubled it). Owner review 1 Dec 2026."""
    text = re.sub(r"\b([Yy]our) the (Sun|Moon)\b", r"\1 \2", text)
    text = re.sub(r"\bhouse house\b", "house", text)
    return re.sub(r"\b([Tt]he) the (Sun|Moon)\b", r"\1 \2", text)


def _lengthen_short(r, t, used):
    """After the house names are shortened an answer can fall under 40 words: add one plain fact about the
    question's house before its tip (short house form, since the topic has already named it)."""
    frames = library("frames")
    for q in t["qa"]:
        if not q.get("para") or len(q["para"][0].split()) >= MIN_WORDS or t["key"] == "dashas":
            continue
        qid = q["qid"]
        hf = pick_fresh(r, qid, "house_fact", frames["house_fact"], used)
        if not hf:
            continue
        hq = question_house(qid, t["key"])
        new = []
        for i, lang in ((0, "en"), (1, "hi")):
            ss = sentences(q["para"][i])
            fact = _end(_cap(fill(hf[i], _detail_ctx(r, hq, lang))), lang)
            fact = shorten_houses(fact, lang, {hq})
            new.append(" ".join(ss[:-1] + [fact, ss[-1]]))
        q["para"] = tuple(new)


# ------------------------------------------------------------------ checks used by the tests
SENT = re.compile(r"(?<=[.!?।])\s+")


def sentences(text):
    return [s for s in SENT.split(text) if s.strip()]


_MONTH = r"(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)"
_PLANETS = r"\b(?:the )?(?:Sun|Moon|Mars|Mercury|Jupiter|Venus|Saturn|Rahu|Ketu)\b"


def sentence_key(sentence):
    """A sentence with its dates, ages, numbers and planet names taken out: two sentences with the same key say
    the same thing (final review 3: no sentence may appear twice within one topic)."""
    t = re.sub(_MONTH + r" \d{4}", "<date>", sentence)
    t = re.sub(r"\d+(?:st|nd|rd|th)?", "<n>", t)
    t = re.sub(_PLANETS, "<planet>", t)
    return re.sub(r"\s+", " ", t).strip().lower()


REMEDY = re.compile(r"\bremed(?:y|ies)\b|^Tradition suggests|^Traditionally, ", re.I)


def remedy_sentences(text):
    return [s for s in sentences(text) if REMEDY.search(s) and "guarantee" in s]


def terms_in(sentence):
    found = []
    for term in TERMS:
        if re.search(r"\b" + re.escape(term) + r"\b", sentence):
            found.append(term)
    # one name counts once: "Neecha Bhanga Raj Yoga", "Harsha Yoga (Viparita Raj)", "Mahapurusha" inside a yoga gloss
    if "Neecha Bhanga" in found and "Raj Yoga" in found and \
            not re.search(r"(?<!Bhanga )\bRaj Yoga\b", sentence):
        found.remove("Raj Yoga")
    if "Mahapurusha" in found and len(found) > 1:
        found.remove("Mahapurusha")
    return found


BANNED_EN = [r"\bdeath\b", r"\bdie\b", r"\bdies\b", r"\bdying\b", r"\blifespan\b", r"\blongevity\b",
             r"\bfatal\b", r"\bterminal\b", r"\bcancer\b", r"\bdiabetes\b", r"\binfertil", r"\bbarren\b",
             r"\bdivorce\b", r"\bcertainly\b", r"\bdefinitely\b", r"\bdiagnos", r"\bwidow"]


def guarantee_ok(sentence):
    """A sentence may mention a guarantee only to deny it."""
    if not re.search(r"guarant", sentence, re.I):
        return True
    return bool(re.search(r"\b(not|no|never|nothing|none)\b[^.;]*guarant|guarant[^.;]*\bnot\b", sentence, re.I))
BANNED_HI = ["मृत्यु", "मौत", "आयु कम", "निःसन्तान", "बाँझ", "तलाक निश्चित", "निश्चित रूप से"]

# Appearance text (You at a Glance, and any later "Physical Build and Appearance" section) describes only height,
# build and frame, face, complexion, eyes and hair. These words must never appear in it, in either language, even
# where a classical text uses them (owner's rule, 29 Nov 2026).
BODY_BANNED_EN = [r"\bbreasts?\b", r"\bbust\b", r"\bbosom", r"\bcleavage\b", r"\bchest", r"\bwaist",
                  r"\bhips?\b", r"\bthighs?\b", r"\bbuttock", r"\bbottom\b", r"\bbelly\b", r"\bnavel\b",
                  r"\bgenital", r"\bgroin\b", r"\bcurv(e|es|y|aceous)\b", r"\bfigure\b", r"\bsensual",
                  r"\bsexy\b", r"\btorso\b", r"\blegs?\b", r"\bbody shape\b"]
BODY_BANNED_HI = ["स्तन", "उरोज", "वक्ष", "छाती", "कमर", "कटि", "नितम्ब", "नितंब", "कूल्हे", "कूल्हा", "जाँघ", "जांघ",
                  "जंघा", "नाभि", "पेट", "गुप्तांग", "कामुक", "सुडौल"]


def appearance_ok(text, lang="en"):
    """False when appearance text names an intimate part of the body (or a word close to one)."""
    if lang == "en":
        return not any(re.search(p, text, re.I) for p in BODY_BANNED_EN)
    return not any(w in text for w in BODY_BANNED_HI)
