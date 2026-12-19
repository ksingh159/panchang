# core/utils/gem_facts.py
"""
What a buyer meets in the market for each of the nine gems, and where the rules come from.

Sources (named on the page):
  - Jataka Parijata (Vaidyanatha Dikshita) 2.21: the planet -> gem verse (quoted in full below).
  - Brihat Samhita (Varahamihira, 6th century) ch. 80-83: ratna pariksha, pearls, rubies (padmaraga), emeralds.
  - Garuda Purana, Purva khanda, from ch. 68: ratna pariksha (origin, qualities and flaws of each gem).
  - Brihat Parashara Hora Shastra: house lordship (trikona lords good, 6/8/12 lords troublesome), the base of the
    Lagna rule in gemstones.py. The texts do not give a "wear this stone for this Lagna" table: that table is the
    later practice of applying BPHS lordship to the Jataka Parijata gems.
  - Mani Mala (S. M. Tagore, 1879-81): a compilation of the Sanskrit gem literature.
Market and lab facts (varieties, prices, treatments, ratti) are trade practice, not scripture; the prose for them is
in gem_text.py.
"""

P = lambda en, hi: (en, hi)  # noqa: E731

# Jataka Parijata 2.21 (public domain). Gem per planet, "su-jatyam amalam": well-born and flawless.
VERSE = ("माणिक्यं तरणेः सुजात्यममलं मुक्ताफलं शीतगोः\n"
         "माहेयस्य च विद्रुमं मरकतं सौम्यस्य गारुत्मतम्।\n"
         "देवेज्यस्य च पुष्परागमसुराचार्यस्य वज्रं शनेः\n"
         "नीलं निर्मलमन्ययोश्च गदिते गोमेदवैदूर्यके॥")
VERSE_MEANING = P(
    "For the Sun a ruby of good birth and without flaw; a pearl for the Moon; coral for Mars; emerald for Mercury; "
    "pushparaga (yellow sapphire) for Jupiter; diamond for Venus; a flawless blue sapphire for Saturn; and for the other "
    "two (Rahu and Ketu), gomed and vaidurya (cat's eye).",
    "सूर्य के लिए उत्तम जाति का निर्दोष माणिक्य, चन्द्रमा के लिए मोती, मंगल के लिए मूंगा, बुध के लिए पन्ना, गुरु के लिए "
    "पुखराज, शुक्र के लिए हीरा, शनि के लिए निर्मल नीलम, और शेष दो (राहु, केतु) के लिए गोमेद और वैदूर्य (लहसुनिया)।")

# (title, note, link to a public translation or None). Titles carry *...* so they render in italics.
BOOKS = [
    (P("*Jataka Parijata* (Vaidyanatha Dikshita, 15th century), chapter 2, verse 21",
       "*जातक पारिजात* (वैद्यनाथ दीक्षित, 15वीं शताब्दी), अध्याय 2, श्लोक 21"),
     P("The verse that assigns a gem to each of the nine planets and asks that it be of good origin and flawless.",
       "वह श्लोक जो नवग्रहों को उनके रत्न देता है और कहता है कि रत्न उत्तम उत्पत्ति का और निर्दोष हो।"), None),
    (P("*Brihat Samhita* (Varahamihira, 6th century), chapters 80 to 83",
       "*बृहत् संहिता* (वराहमिहिर, छठी शताब्दी), अध्याय 80 से 83"),
     P("Ratna pariksha, the examination of gems: how to judge diamonds, pearls, rubies and emeralds. It holds that a "
       "good gem brings prosperity and a flawed one brings misery.",
       "रत्न परीक्षा: हीरा, मोती, माणिक और पन्ने की परख। इसके अनुसार उत्तम रत्न समृद्धि और दोषयुक्त रत्न कष्ट देता है।"),
     "https://www.wisdomlib.org/hinduism/book/brihat-samhita/d/doc229343.html"),
    (P("*Garuda Purana*, Purva khanda, chapters 68 onward", "*गरुड़ पुराण*, पूर्व खण्ड, अध्याय 68 से"),
     P("Ratna pariksha: the origin, qualities and flaws of each gem, and the need for an expert examiner.",
       "रत्न परीक्षा: हर रत्न की उत्पत्ति, गुण-दोष, और परखने के लिए जानकार की आवश्यकता।"),
     "https://www.wisdomlib.org/hinduism/book/the-garuda-purana-dutt/d/doc122548.html"),
    (P("*Brihat Parashara Hora Shastra*", "*बृहत् पाराशर होरा शास्त्र*"),
     P("House lordship: the lords of the trikona houses (the 1st, 5th and 9th, the 'trines') are favourable, and the "
       "lords of the 6th, 8th and 12th are troublesome. The Lagna-wise gem rule comes from applying this.",
       "भावों के स्वामी का सिद्धान्त: त्रिकोण भावों (1, 5, 9) के स्वामी शुभ, और 6, 8, 12 भाव के स्वामी कष्टकारी। लग्न अनुसार "
       "रत्न का नियम इसी से बनता है।"), None),
    (P("*Mani Mala* (S. M. Tagore, 1879-81)", "*मणि माला* (एस. एम. टैगोर, 1879-81)"),
     P("A 19th-century compilation of the Sanskrit gem literature, with the planet-gem table.",
       "संस्कृत रत्न-साहित्य का 19वीं शताब्दी का संकलन, ग्रह-रत्न सारणी सहित।"), None),
]

# Nakshatras in Vimshottari order: the lord of nakshatra i is NAK_LORDS[i % 9].
NAK_LORDS = ("Ketu", "Venus", "Sun", "Moon", "Mars", "Rahu", "Jupiter", "Saturn", "Mercury")
DAY_OF = {"Sun": 0, "Moon": 1, "Mars": 2, "Mercury": 3, "Jupiter": 4, "Venus": 5, "Saturn": 6, "Rahu": 6, "Ketu": 2}
RIKTA = (4, 9, 14)

SANSKRIT = {"Sun": "माणिक्य, पद्मराग", "Moon": "मुक्ता, मौक्तिक", "Mars": "विद्रुम, प्रवाल", "Mercury": "मरकत",
            "Jupiter": "पुष्पराग", "Venus": "वज्र, हीरक", "Saturn": "इन्द्रनील", "Rahu": "गोमेद", "Ketu": "वैदूर्य"}


def wearing_dates(planet, place, start, count=3, months=4):
    """The next good dates to first wear the gem: the planet's weekday, Shukla paksha, not Rikta tithi or Amavasya;
    "best" when the Moon's nakshatra at sunrise is one of the planet's own. [{"date", "best", "nakshatra", "tithi",
    "sunrise", "hora_end"}], best ones first within the window, then by date."""
    from datetime import timedelta
    from .calendar_data import month
    from .constants import NAKSHATRA_NAMES
    want = DAY_OF[planet]
    own = {n for i, n in enumerate(NAKSHATRA_NAMES) if NAK_LORDS[i % 9] == planet}
    out = []
    y, m = start.year, start.month
    for _ in range(months):
        for d in month(y, m, place)["days"]:
            if d["date"] < start or d["weekday"] != want or d["paksha"] != "Shukla":
                continue
            if d["tithi_no"] in RIKTA or d["amavasya"] or d["grahan"]:
                continue
            hora = (d["sunset"] - d["sunrise"]) / 12
            out.append({"date": d["date"], "best": d["nakshatra"] in own, "nakshatra": d["nakshatra"],
                        "tithi": d["tithi"], "sunrise": d["sunrise"], "hora_end": d["sunrise"] + hora})
        m += 1
        if m == 13:
            y, m = y + 1, 1
    best = [x for x in out if x["best"]][:1]
    rest = [x for x in out if x not in best][:count - len(best)]
    return sorted(best + rest, key=lambda x: x["date"])[:count] if out else []
