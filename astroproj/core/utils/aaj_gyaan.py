# core/utils/aaj_gyaan.py
""""Aaj ka gyaan": a few lines about today's tithi and nakshatra, so the daily page teaches something new each day.

Tithi deities follow the list given in the Muhurta texts (Muhurta Chintamani, Shubhashubha prakarana) and repeated
in most printed panchangs; nakshatra deities and pada syllables come from naamkaran.NAKSHATRAS; nakshatra lords
are the Vimshottari order (Ketu, Shukra, Surya, Chandra, Mangal, Rahu, Guru, Shani, Budh, repeating).
"""
from .constants import NAKSHATRA_NAMES
from .naamkaran import NAKSHATRAS

# Tithi (1-15) -> (deity English, deity Hindi). Purnima is 15; Amavasya is handled apart.
TITHI_DEITY = {
    1: ("Agni", "अग्नि"), 2: ("Brahma", "ब्रह्मा"), 3: ("Gauri", "गौरी"), 4: ("Ganesha", "गणेश"),
    5: ("the Nagas", "नाग देवता"), 6: ("Kartikeya", "कार्तिकेय"), 7: ("Surya", "सूर्य"), 8: ("Shiva", "शिव"),
    9: ("Durga", "दुर्गा"), 10: ("Yama", "यम"), 11: ("the Vishvedevas", "विश्वेदेव"), 12: ("Vishnu", "विष्णु"),
    13: ("Kamadeva", "कामदेव"), 14: ("Shiva", "शिव"), 15: ("Chandra", "चन्द्र"),
}
AMAVASYA_DEITY = ("the Pitris (ancestors)", "पितर")
TITHI_NUMBER = {"Pratipada": 1, "Dwitiya": 2, "Tritiya": 3, "Chaturthi": 4, "Panchami": 5, "Shashthi": 6,
                "Saptami": 7, "Ashtami": 8, "Navami": 9, "Dashami": 10, "Ekadashi": 11, "Dwadashi": 12,
                "Trayodashi": 13, "Chaturdashi": 14, "Purnima": 15, "Amavasya": 30}
# Nandaa, Bhadraa, Jayaa, Riktaa, Poornaa: the five tithi groups a muhurat is read by
TITHI_GROUP = {1: ("Nanda (joy)", "नन्दा (आनन्द देने वाली)"), 2: ("Bhadra (welfare)", "भद्रा (कल्याण देने वाली)"),
               3: ("Jaya (victory)", "जया (विजय देने वाली)"), 4: ("Rikta (empty)", "रिक्ता (रिक्त, शुभ कार्य टाले जाते हैं)"),
               0: ("Purna (full)", "पूर्णा (पूर्णता देने वाली)")}
NAK_DEITY_HI = {
    "Ashwini Kumaras": "अश्विनी कुमार", "Yama": "यम", "Agni": "अग्नि", "Prajapati (Brahma)": "प्रजापति (ब्रह्मा)",
    "Soma": "सोम (चन्द्र)", "Rudra": "रुद्र", "Aditi": "अदिति", "Brihaspati": "बृहस्पति", "the Nagas": "नाग देवता",
    "the Pitris (ancestors)": "पितर", "Bhaga": "भग", "Aryaman": "अर्यमा", "Savitr (the Sun)": "सविता (सूर्य)",
    "Tvashtr (Vishwakarma)": "त्वष्टा (विश्वकर्मा)", "Vayu": "वायु", "Indra and Agni": "इन्द्र और अग्नि",
    "Mitra": "मित्र", "Indra": "इन्द्र", "Nirriti": "निऋति", "Apah (the waters)": "आपः (जल देवता)",
    "the Vishvedevas": "विश्वेदेव", "Vishnu": "विष्णु", "the Vasus": "अष्ट वसु", "Varuna": "वरुण",
    "Aja Ekapada": "अजैकपाद", "Ahir Budhnya": "अहिर्बुध्न्य", "Pushan": "पूषा",
}
LORDS = [("Ketu", "केतु"), ("Venus", "शुक्र"), ("Sun", "सूर्य"), ("Moon", "चन्द्र"), ("Mars", "मंगल"),
         ("Rahu", "राहु"), ("Jupiter", "गुरु"), ("Saturn", "शनि"), ("Mercury", "बुध")]


def _nak_index(name):
    names = [n[0] for n in NAKSHATRAS]
    if name in names:
        return names.index(name)
    if name in NAKSHATRA_NAMES:                 # spellings differ slightly between modules
        return NAKSHATRA_NAMES.index(name)
    return None


def today(paksha_tithi, nakshatra):
    """{"tithi": {...}, "nakshatra": {...}} for the day's sunrise tithi ("Shukla Paksha Ashtami") and nakshatra."""
    out = {}
    name = (paksha_tithi or "").split()[-1] if paksha_tithi else ""
    n = TITHI_NUMBER.get(name)
    if n:
        deity = AMAVASYA_DEITY if n == 30 else TITHI_DEITY[n]
        group = TITHI_GROUP[0 if n in (15, 30) else n % 5]
        out["tithi"] = {"deity": deity, "group": group, "number": 15 if n == 30 else n}
    i = _nak_index(nakshatra)
    if i is not None:
        en, hi, deity, letters_hi, letters_en = NAKSHATRAS[i]
        out["nakshatra"] = {"number": i + 1, "deity": (deity, NAK_DEITY_HI.get(deity, deity)),
                            "lord": LORDS[i % 9], "letters": (letters_en, letters_hi)}
    return out
