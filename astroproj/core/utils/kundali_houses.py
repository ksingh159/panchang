# core/utils/kundali_houses.py
"""
A reading of the twelve houses of one birth chart (D1, whole-sign houses from the Lagna), each confirmed in the
divisional chart that Parashara assigns to that area of life.

For every house it weighs, in the commonly taught Parashari way:
    the house lord   - its dignity (exalted, own, friend's, neutral, enemy's or debilitated sign, combust)
                       and the house it sits in (kendra, trikona, gain house, or the hidden houses 6, 8, 12)
    occupants        - gentle (natural benefic) planets protect a house; harsh (natural malefic) planets press
                       on it, except in the upachaya houses 3, 6, 10 and 11, where they help
    aspects          - Jupiter's aspect protects; Saturn's and Mars's press (again, they help in upachaya houses)
    the karaka       - the planet that naturally signifies the area (Venus for marriage, Jupiter for children ...)
    the varga        - the house lord's dignity in that house's divisional chart and its house from that chart's
                       own Lagna: D9 for the self, marriage, fortune and the hidden houses, D2 for wealth, D3 for
                       siblings, D4 for home, D7 for children, D10 for career, D30 for illness and debts.

Each house gets a verdict (strong, supportive, mixed, needs care) and a short paragraph, in English and Hindi.
These are classical indications, not certainties, and the text says so.
"""
from ..pdf import i18n
from . import kundali_yogas, varga
from .kundali_yogas import (COMBUST, DEBIL, EXALT, FRIENDS, HI_ORD, KENDRA, LORD, OWN, SEVEN, SPECIAL_ASPECTS,
                            TRIKONA, DUSTHANA, Chart, _count, _ord)

ENEMIES = {"Sun": {"Venus", "Saturn"}, "Moon": set(), "Mars": {"Mercury"}, "Mercury": {"Moon"},
           "Jupiter": {"Mercury", "Venus"}, "Venus": {"Sun", "Moon"}, "Saturn": {"Sun", "Moon", "Mars"}}
UPACHAYA = {3, 6, 10, 11}

TOPIC = {
    1: (("Self, body and personality", "स्वयं, शरीर और स्वभाव"), "Sun"),
    2: (("Wealth, family and speech", "धन, कुटुम्ब और वाणी"), "Jupiter"),
    3: (("Courage, effort and siblings", "पराक्रम, परिश्रम और भाई-बहन"), "Mars"),
    4: (("Home, mother, property and peace of mind", "घर, माता, भूमि-भवन और मन की शान्ति"), "Moon"),
    5: (("Intelligence, education and children", "बुद्धि, विद्या और सन्तान"), "Jupiter"),
    6: (("Health, debts, rivals and service", "स्वास्थ्य, ऋण, शत्रु और सेवा"), "Mars"),
    7: (("Marriage and partnerships", "विवाह और साझेदारी"), "Venus"),
    8: (("Longevity, sudden events and hidden matters", "आयु, आकस्मिक घटनाएँ और गुप्त विषय"), "Saturn"),
    9: (("Fortune, father, dharma and teachers", "भाग्य, पिता, धर्म और गुरु"), "Jupiter"),
    10: (("Career, status and reputation", "कर्म, पद और प्रतिष्ठा"), "Sun"),
    11: (("Income, gains and friends", "आय, लाभ और मित्र"), "Jupiter"),
    12: (("Expenses, foreign lands, sleep and liberation", "व्यय, विदेश, निद्रा और मोक्ष"), "Saturn"),
}
# The divisional chart each house is confirmed in, and what that chart is read for
HOUSE_VARGA = {1: 9, 2: 2, 3: 3, 4: 4, 5: 7, 6: 30, 7: 9, 8: 9, 9: 9, 10: 10, 11: 9, 12: 9}
VARGA_FOR = {
    9: ("Navamsha (D9), the chart that confirms the birth chart", "जन्म कुण्डली की पुष्टि करने वाली नवमांश (D9) कुण्डली"),
    2: ("Hora (D2), the chart for wealth", "धन की होरा (D2) कुण्डली"),
    3: ("Drekkana (D3), the chart for siblings and courage", "भाई-बहन और पराक्रम की द्रेष्काण (D3) कुण्डली"),
    4: ("Chaturthamsha (D4), the chart for home and property", "भूमि-भवन की चतुर्थांश (D4) कुण्डली"),
    7: ("Saptamsha (D7), the chart for children", "सन्तान की सप्तमांश (D7) कुण्डली"),
    10: ("Dashamsha (D10), the chart for career", "कर्म की दशमांश (D10) कुण्डली"),
    30: ("Trimshamsha (D30), the chart for illness and misfortune", "रोग और अरिष्ट की त्रिंशांश (D30) कुण्डली"),
}
# Extra divisional checks: the 5th house also covers education, which the textbooks read in the Siddhamsha (D24)
EXTRA_VARGA = {5: 24}
VARGA_FOR[24] = ("Siddhamsha (D24), the chart for education and learning", "विद्या की सिद्धांश (D24) कुण्डली")
VARGA_FOR_MARRIAGE = ("Navamsha (D9), the chart for marriage", "विवाह की नवमांश (D9) कुण्डली")

VERDICT = {"strong": ("Strong", "बलवान"), "good": ("Supportive", "सहायक"), "mixed": ("Mixed", "मिश्रित"),
           "care": ("Needs care", "सावधानी")}


# ----------------- small words -----------------
def _pe(p, start=False):
    """English planet name with 'the' for the Sun and the Moon."""
    name = i18n.planet(p, "en")
    if p in ("Sun", "Moon"):
        return ("The " if start else "the ") + name
    return name


def _ph(p):
    return i18n.planet(p, "hi")


def _cap(text):
    return text[:1].upper() + text[1:]


def _list_en(items):
    items = list(items)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def _list_hi(items):
    items = list(items)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " और " + items[-1]


def _hen(n):
    return f"{_ord(n)} house"


def _hhi(n):
    return f"{HI_ORD[n]} भाव"


def _sen(s):
    return i18n.sign(s, "en")


def _shi(s):
    return i18n.sign(s, "hi")


# ----------------- dignity -----------------
def dignity(planet, sign):
    """'exalted', 'own', 'friend', 'neutral', 'enemy' or 'debilitated' for a planet in a sign (any chart)."""
    if planet not in SEVEN:
        return "neutral"
    if EXALT.get(planet) == sign:
        return "exalted"
    if DEBIL.get(planet) == sign:
        return "debilitated"
    if sign in OWN.get(planet, ()):
        return "own"
    lord = LORD[sign]
    if lord in FRIENDS.get(planet, ()):
        return "friend"
    if lord in ENEMIES.get(planet, ()):
        return "enemy"
    return "neutral"


DIGNITY_SCORE = {"exalted": 2, "own": 2, "friend": 1, "neutral": 0, "enemy": -1, "debilitated": -2}
DIGNITY_EN = {"exalted": "its sign of exaltation, where it is at its strongest", "own": "its own sign",
              "friend": "a friend's sign", "neutral": "a neutral sign", "enemy": "an enemy's sign",
              "debilitated": "its sign of debilitation, where it is weakest"}
DIGNITY_HI = {"exalted": "जो उसकी उच्च राशि है, जहाँ वह सर्वाधिक बली होता है", "own": "जो उसकी अपनी राशि है",
              "friend": "जो मित्र की राशि है", "neutral": "जो सम राशि है", "enemy": "जो शत्रु की राशि है",
              "debilitated": "जो उसकी नीच राशि है, जहाँ वह सबसे निर्बल होता है"}
DIGNITY_SHORT = {"exalted": ("exalted", "उच्च"), "own": ("own sign", "स्वराशि"), "friend": ("friendly sign", "मित्र राशि"),
                 "neutral": None, "enemy": ("enemy sign", "शत्रु राशि"), "debilitated": ("debilitated", "नीच")}


def _combust(ch, planet):
    if planet not in COMBUST:
        return None
    gap = abs((ch.lon[planet] - ch.lon["Sun"] + 180) % 360 - 180)
    return gap if gap < COMBUST[planet] else None


def _aspecting(ch, house):
    """Planets (not in the house) that cast a full Parashari aspect on it."""
    sign = (ch.asc + house - 1) % 12
    out = []
    for p in SEVEN:
        if ch.sign[p] == sign:
            continue
        n = _count(ch.sign[p], sign)
        if n == 7 or n in SPECIAL_ASPECTS.get(p, ()):
            out.append(p)
    return out


def _moon_gentle(ch):
    """The Moon counts as gentle when waxing or near full (more than 72° from the Sun)."""
    return abs((ch.lon["Moon"] - ch.lon["Sun"] + 180) % 360 - 180) > 72


# ----------------- placement of the lord -----------------
def _lord_place(house, lord_house):
    """(score, English sentence, Hindi sentence) on what the lord's house means for this house."""
    if lord_house == house:
        return 2, ("A lord in its own house guards it well.", "स्वामी का अपने ही भाव में होना उसकी अच्छी रक्षा करता है।")
    if house in DUSTHANA and lord_house in DUSTHANA:
        return 1, ("A lord of a difficult house placed in another difficult house tends to cancel its own trouble "
                   "(a Viparita pattern), so the problems of this house stay smaller than they look.",
                   "दुःस्थान का स्वामी दूसरे दुःस्थान में हो तो कष्ट स्वयं कटता है (विपरीत योग जैसा), अतः इस भाव की "
                   "समस्याएँ जितनी दिखती हैं उससे छोटी रहती हैं।")
    if lord_house == 1:
        return 2, ("With its lord in the Lagna, this area is closely tied to your own life and efforts, and "
                   "usually does well.",
                   "स्वामी लग्न में होने से यह क्षेत्र सीधे आपके जीवन और प्रयास से जुड़ता है और प्रायः अच्छा फल देता है।")
    if lord_house in (4, 7, 10):
        return 1, ("A lord in a kendra gives this area steady, lasting support.",
                   "केन्द्र में स्वामी इस क्षेत्र को स्थिर और टिकाऊ सहारा देता है।")
    if lord_house in (5, 9):
        return 2, ("A lord in a trikona is a fortunate placement; this area tends to be blessed.",
                   "त्रिकोण में स्वामी भाग्यशाली स्थिति है; यह क्षेत्र प्रायः फलता-फूलता है।")
    if lord_house in (2, 11):
        return 1, ("A lord in a house of gains links this area with income and savings.",
                   "धन-लाभ स्थान में स्वामी इस क्षेत्र को आय और बचत से जोड़ता है।")
    if lord_house == 3:
        return 0, ("From the 3rd house, its results come through your own initiative and effort.",
                   "तीसरे भाव से इसका फल आपके अपने साहस और परिश्रम से आता है।")
    if lord_house == 6:
        return -1, ("From the 6th house, results come after obstacles, competition or debts are dealt with.",
                    "छठे भाव से फल बाधा, प्रतिस्पर्धा या ऋण से निपटने के बाद मिलता है।")
    if lord_house == 8:
        return -2, ("From the 8th house, this area sees ups and downs and sudden changes.",
                    "आठवें भाव से इस क्षेत्र में उतार-चढ़ाव और अचानक बदलाव आते हैं।")
    return -1, ("From the 12th house, this area can bring expense, distance or links with foreign lands.",
                "बारहवें भाव से इस क्षेत्र में व्यय, दूरी या विदेश से सम्बन्ध रहता है।")


# ----------------- the varga check -----------------
def _varga_check(ch, house, lord, asc_lon, n=None):
    """(score, (English, Hindi)) for the house lord in this house's divisional chart (or in D-``n``)."""
    n = n or HOUSE_VARGA[house]
    vs = varga.varga_sign(ch.lon[lord], n)
    dig = dignity(lord, vs)
    score = 1 if dig in ("exalted", "own") else 0 if dig in ("friend", "neutral") else -1
    name = VARGA_FOR_MARRIAGE if house == 7 and n == 9 else VARGA_FOR[n]
    en = f"In the {name[0]}, {_pe(lord)} is in {_sen(vs)}, {DIGNITY_EN[dig]}"
    hi = f"{name[1]} में {_ph(lord)} {_shi(vs)} राशि में हैं, {DIGNITY_HI[dig]}"
    if asc_lon is not None:
        vh = _count(varga.varga_sign(asc_lon, n), vs)
        if vh in KENDRA | TRIKONA:
            score += 1
            en += f", and in the {_hen(vh)} from that chart's Lagna, a strong place"
            hi += f", और उस कुण्डली के लग्न से {_hhi(vh)} में, जो बलवान स्थान है"
        elif vh in DUSTHANA:
            score -= 1
            en += f", and in the {_hen(vh)} from that chart's Lagna, a hidden house"
            hi += f", और उस कुण्डली के लग्न से {_hhi(vh)} में, जो दुःस्थान है"
    if n == 9 and vs == ch.sign[lord]:
        score += 1
        en += ". It holds the same sign as in the birth chart (vargottama), which adds real strength"
        hi += "। ये जन्म कुण्डली वाली ही राशि में हैं (वर्गोत्तम), जिससे वास्तविक बल मिलता है"
    elif vs == ch.sign[lord]:
        en += ". It holds the same sign as in the birth chart, which steadies it"
        hi += "। ये जन्म कुण्डली वाली ही राशि में हैं, जिससे स्थिरता मिलती है"
    if asc_lon is not None:
        # The same house inside the varga (D10's 10th, D9's 7th, D7's 5th ...) and where its own lord sits there.
        va = varga.varga_sign(asc_lon, n)
        hs = (va + house - 1) % 12
        vl = LORD[hs]
        vls = varga.varga_sign(ch.lon[vl], n)
        vd = dignity(vl, vls)
        vlh = _count(va, vls)
        part = (1 if vd in ("exalted", "own") else -1 if vd in ("debilitated", "enemy") else 0) + \
               (1 if vlh in KENDRA | TRIKONA else -1 if vlh in DUSTHANA else 0)
        score += max(-1, min(1, part))
        place_en = ("a strong place" if vlh in KENDRA | TRIKONA else "a hidden house" if vlh in DUSTHANA else
                    "a neutral place")
        place_hi = "बलवान स्थान" if vlh in KENDRA | TRIKONA else "दुःस्थान" if vlh in DUSTHANA else "सामान्य स्थान"
        same = " (the same planet)" if vl == lord else ""
        en += (f". Within the D{n} itself, its {_hen(house)} falls in {_sen(hs)}, ruled by {_pe(vl)}{same}, which "
               f"sits in {_sen(vls)}, {DIGNITY_EN[vd]}, in that chart's {_hen(vlh)}, {place_en}")
        hi += (f"। D{n} कुण्डली में भी {_hhi(house)} की राशि {_shi(hs)} है, जिसके स्वामी {_ph(vl)} "
               f"{_shi(vls)} में हैं, {DIGNITY_HI[vd]}, उस कुण्डली के {_hhi(vlh)} में, जो {place_hi} है")
    if score >= 1:
        en += ". This confirms what the birth chart promises."
        hi += "। यह जन्म कुण्डली के वादे की पुष्टि करता है।"
    elif score <= -1:
        en += ". This weakens the promise, so results here need more patience and effort."
        hi += "। इससे वादा कुछ कमज़ोर होता है, अतः यहाँ फल के लिए अधिक धैर्य और परिश्रम चाहिए।"
    else:
        en += ". This neither adds to nor takes away from the birth chart."
        hi += "। यह जन्म कुण्डली के फल को न बढ़ाता है, न घटाता है।"
    return score, (en, hi)


# ----------------- one house -----------------
def read_house(ch, house, asc_lon=None, dasha_windows=None, neecha_bhanga=()):
    sign = (ch.asc + house - 1) % 12
    lord = ch.lord(house)
    (topic, karaka) = TOPIC[house]
    en, hi = [], []
    score = 0

    # 1. sign, lord and the lord's placement
    ldig = dignity(lord, ch.sign[lord])
    lh = ch.house(lord)
    pscore, pe, ph = (lambda r: (r[0], r[1][0], r[1][1]))(_lord_place(house, lh))
    score += pscore + DIGNITY_SCORE[ldig]
    en.append(f"This house falls in {_sen(sign)} and is ruled by {_pe(lord)}.")
    hi.append(f"यह भाव {_shi(sign)} राशि का है और इसके स्वामी {_ph(lord)} हैं।")
    if lh == house:
        en.append(f"{_cap(_pe(lord))} sits right here in {DIGNITY_EN[ldig]}.")
        hi.append(f"{_ph(lord)} यहीं {_shi(sign)} राशि में बैठे हैं, {DIGNITY_HI[ldig]}।")
    else:
        en.append(f"{_cap(_pe(lord))} sits in your {_hen(lh)}, in {_sen(ch.sign[lord])}, {DIGNITY_EN[ldig]}.")
        hi.append(f"{_ph(lord)} आपके {_hhi(lh)} में {_shi(ch.sign[lord])} राशि में हैं, {DIGNITY_HI[ldig]}।")
    gap = _combust(ch, lord)
    if gap is not None:
        score -= 1
        en.append(f"{_cap(_pe(lord))} is also combust, only {gap:.0f}° from the Sun, which dims what it can deliver.")
        hi.append(f"{_ph(lord)} सूर्य से केवल {gap:.0f}° पर अस्त भी हैं, जिससे इसका फल मन्द होता है।")
    if ldig == "debilitated" and lord in neecha_bhanga:
        score += 2
        en.append(f"Its debilitation is cancelled (Neecha Bhanga), so {_pe(lord)} gains strength with time and "
                  f"can still deliver after early struggle.")
        hi.append(f"इसकी नीचता भंग है (नीच भंग), अतः {_ph(lord)} समय के साथ बल पाते हैं और आरम्भिक संघर्ष के बाद "
                  f"भी फल दे सकते हैं।")
    en.append(pe)
    hi.append(ph)

    lord_part = score                   # the lord: placement (pscore) and dignity, combustion, Neecha Bhanga
    # 2. planets in the house
    occ = [p for p in SEVEN + ("Rahu", "Ketu") if p in ch.sign and ch.sign[p] == sign]
    others = [p for p in occ if p != lord]
    gentle = [p for p in others if p in ("Jupiter", "Venus", "Mercury") or (p == "Moon" and _moon_gentle(ch))]
    harsh = [p for p in others if p not in gentle]
    if not occ:
        en.append("No planet sits in this house, so its results depend mainly on its lord.")
        hi.append("इस भाव में कोई ग्रह नहीं है, अतः इसका फल मुख्यतः स्वामी पर निर्भर है।")
    else:
        def _tagged(p, lang):
            d = DIGNITY_SHORT.get(dignity(p, ch.sign[p]))
            name = _pe(p) if lang == 0 else _ph(p)
            return f"{name} ({d[lang]})" if d else name
        if gentle:
            score += len(gentle)
            en.append(f"{_cap(_list_en([_tagged(p, 0) for p in gentle]))} {'sits' if len(gentle) == 1 else 'sit'} here; "
                      f"{'a gentle planet protects' if len(gentle) == 1 else 'gentle planets protect'} this house.")
            hi.append(f"{_list_hi([_tagged(p, 1) for p in gentle])} यहाँ बैठे हैं; "
                      f"सौम्य ग्रह इस भाव की रक्षा करते हैं।")
        if harsh:
            names_en, names_hi = _cap(_list_en([_tagged(p, 0) for p in harsh])), _list_hi([_tagged(p, 1) for p in harsh])
            if house in UPACHAYA:
                score += len(harsh)
                en.append(f"{names_en} {'is' if len(harsh) == 1 else 'are'} {'also ' if gentle or lh == house else ''}here. In this house harsh planets "
                          f"actually help, giving the drive to compete and grow over time.")
                hi.append(f"{names_hi} भी यहाँ हैं। इस उपचय भाव में क्रूर ग्रह वास्तव में सहायक हैं, जो संघर्ष "
                          f"और समय के साथ उन्नति की शक्ति देते हैं।")
            else:
                score -= len(harsh)
                en.append(f"{names_en} {'is' if len(harsh) == 1 else 'are'} {'also ' if gentle or lh == house else ''}here, "
                          f"{'a harsh planet' if len(harsh) == 1 else 'harsh planets'} that can bring pressure, "
                          f"delay or friction to this area.")
                hi.append(f"{names_hi} भी यहाँ हैं, जो क्रूर ग्रह होने से इस क्षेत्र में दबाव, देरी या टकराव ला "
                          f"सकते हैं।")

    occ_part = score - lord_part
    # 3. aspects
    # Fix 6: aspects from the benefics (Jupiter, Venus, Mercury, a waxing Moon) and from the Lagna lord protect a
    # house: +1 each, +1 more when the aspecting planet is exalted or in its own sign, nothing when it is
    # debilitated. The Lagna lord's aspect counts as protective whatever its nature, and is then not also counted
    # as a harsh aspect.
    all_asp = _aspecting(ch, house)
    l1 = ch.lord(1)
    kind_benefic = {"Jupiter", "Venus", "Mercury"} | ({"Moon"} if _moon_gentle(ch) else set())
    helpers = [p for p in all_asp if p in kind_benefic or p == l1]
    for p in helpers:
        d = dignity(p, ch.sign[p])
        pts = 0 if d == "debilitated" else 2 if d in ("exalted", "own") else 1
        score += pts
        role_en = "the Lagna lord " if p == l1 else ""
        role_hi = "लग्नेश " if p == l1 else ""
        strong_en = ", strong by sign," if pts == 2 else ""
        strong_hi = " (राशि से बली)" if pts == 2 else ""
        if pts == 0:
            en.append(f"{_cap(role_en + _pe(p))} aspects this house, but being debilitated it gives little help.")
            hi.append(f"{role_hi}{_ph(p)} की दृष्टि इस भाव पर है, पर नीच होने से सहायता कम है।")
        elif p == "Jupiter" and p != l1:
            en.append(f"Jupiter's aspect{strong_en} falls on this house and protects it.")
            hi.append(f"गुरु{strong_hi} की दृष्टि इस भाव पर है, जो इसकी रक्षा करती है।")
        else:
            en.append(f"{_cap(role_en + _pe(p))}{strong_en} aspects this house, which supports it.")
            hi.append(f"{role_hi}{_ph(p)}{strong_hi} की दृष्टि इस भाव पर है, जो इसे सहारा देती है।")
    asp = [p for p in all_asp if p in ("Saturn", "Mars")]
    tough = [p for p in asp if p != lord and p != l1]
    if tough:
        if house in UPACHAYA:
            en.append(f"The aspect of {_list_en([_pe(p) for p in tough])} adds push and stamina here.")
            hi.append(f"{_list_hi([_ph(p) for p in tough])} की दृष्टि यहाँ जोश और सहनशक्ति बढ़ाती है।")
        else:
            score -= len(tough)
            en.append(f"The aspect of {_list_en([_pe(p) for p in tough])} adds pressure, so things here may take "
                      f"longer than you would like.")
            hi.append(f"{_list_hi([_ph(p) for p in tough])} की दृष्टि दबाव बढ़ाती है, अतः यहाँ काम अपेक्षा से अधिक "
                      f"समय ले सकते हैं।")

    asp_part = score - lord_part - occ_part
    # 4. the karaka, when it is not the lord
    if karaka != lord:
        kd = dignity(karaka, ch.sign[karaka])
        kc = _combust(ch, karaka) if karaka != "Sun" else None
        if kd in ("exalted", "own"):
            score += 1
            en.append(f"{_pe(karaka, True)}, the natural significator of this area, is strong, which helps.")
            hi.append(f"इस क्षेत्र के कारक {_ph(karaka)} बलवान हैं, जो सहायक है।")
        elif (kd == "debilitated" and karaka not in neecha_bhanga) or kc is not None:
            score -= 1
            en.append(f"{_pe(karaka, True)}, the natural significator of this area, is weak, so do not expect "
                      f"everything here to come easily.")
            hi.append(f"इस क्षेत्र के कारक {_ph(karaka)} निर्बल हैं, अतः यहाँ सब कुछ सहजता से मिलने की आशा न रखें।")

    # 5. the divisional chart
    d1_score = score                    # everything read from the birth chart itself, before the varga check
    vscore, (ve, vh) = _varga_check(ch, house, lord, asc_lon)
    score += vscore
    xscore = 0
    if house in EXTRA_VARGA:
        xscore, (xe, xh) = _varga_check(ch, house, lord, asc_lon, EXTRA_VARGA[house])
        score += max(-1, min(1, xscore))
        ve, vh = f"{ve} {xe}", f"{vh} {xh}"

    verdict = "strong" if score >= 4 else "good" if score >= 1 else "mixed" if score >= -1 else "care"
    windows = dasha_windows([lord] + [p for p in occ if p != lord]) if dasha_windows else []
    return {
        "house": house, "title": topic, "sign": (_sen(sign), _shi(sign)), "lord": (i18n.planet(lord, "en"), _ph(lord)),
        "occupants": [(i18n.planet(p, "en"), _ph(p)) for p in occ],
        "verdict": verdict, "verdict_label": VERDICT[verdict], "score": score,
        "parts": {"d1": d1_score, "lord_place": pscore, "lord_dignity": lord_part - pscore, "occupants": occ_part,
                  "aspects": asp_part, "karaka": d1_score - lord_part - occ_part - asp_part, "varga": vscore, "varga_n": HOUSE_VARGA[house], "varga_extra": xscore,
                  "varga_extra_n": EXTRA_VARGA.get(house)},
        "text": (" ".join(en), " ".join(hi)), "varga": (ve, vh), "dashas": windows,
    }


def houses(signs, lons, asc, asc_lon=None, dasha_windows=None):
    """The twelve houses, 1 to 12. signs/lons need the seven planets plus Rahu and Ketu."""
    if any(p not in signs or p not in lons for p in SEVEN):
        return []
    ch = Chart(signs, lons, asc)
    nb = {p for y in kundali_yogas.neecha_bhanga(ch) if y["strength"] != "cancelled" for p in y["planets"]}
    return [read_house(ch, h, asc_lon, dasha_windows, nb) for h in range(1, 13)]
