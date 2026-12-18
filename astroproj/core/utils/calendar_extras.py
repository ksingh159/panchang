# core/utils/calendar_extras.py
"""
Everything the downloadable calendar shows besides our own festival engine (festival_calculations.py):

    regional(year)      festivals of every region and the big melas, by tithi, by solar month, or by nakshatra in a
                        solar month (Onam, Karthigai Deepam ...), each with its region
    holidays(year)      central government gazetted holidays (DoPT list, verified year by year; fixed-date ones for
                        other years)
    days(year)          national and international days (Yoga Day, Environment Day ...). No Halloween or Valentine's.

All rows: {"date", "end" (or None), "name": (en, hi), "region": (en, hi) or None, "kind"}.
kind: "regional" | "mela" | "holiday" | "day".

Only the calendar uses these; the site's festival pages and SEO stay on the main engine, so a regional row here
never creates a festival page without content.
"""
import calendar
from datetime import date, timedelta
from functools import lru_cache

from . import festival_calculations as fc
from . import panchang_engine as pe
from . import panchang_store as ps

P = lambda en, hi: (en, hi)  # noqa: E731

# regions
UP_BIHAR = P("UP, Bihar", "उत्तर प्रदेश, बिहार")
BIHAR = P("Bihar, Jharkhand", "बिहार, झारखण्ड")
MAHA = P("Maharashtra", "महाराष्ट्र")
GUJ = P("Gujarat", "गुजरात")
RAJ = P("Rajasthan, MP", "राजस्थान, मध्य प्रदेश")
BENGAL = P("Bengal, Assam, Odisha", "बंगाल, असम, ओडिशा")
ODISHA = P("Odisha", "ओडिशा")
ASSAM = P("Assam", "असम")
TAMIL = P("Tamil Nadu", "तमिलनाडु")
KERALA = P("Kerala", "केरल")
SOUTH = P("South India", "दक्षिण भारत")
PUNJAB = P("Punjab, Haryana", "पंजाब, हरियाणा")
TELANGANA = P("Telangana", "तेलंगाना")
ALL = None

# (en, hi, region, purnimanta month, paksha, tithi 1-15, kaal, both, none)
TITHI = [
    P("Nav Samvatsar / Gudi Padwa / Ugadi", "नव संवत्सर / गुड़ी पड़वा / उगादि") + (P("Maharashtra, Karnataka, AP, Telangana", "महाराष्ट्र, कर्नाटक, आंध्र, तेलंगाना"), "Chaitra", "S", 1, "udaya", "first", "first"),
    P("Cheti Chand", "चेटी चण्ड") + (P("Sindhi", "सिन्धी समाज"), "Chaitra", "S", 2, "udaya", "first", "first"),
    P("Gangaur", "गणगौर") + (RAJ, "Chaitra", "S", 3, "udaya", "first", "first"),
    P("Chaiti Chhath (Sandhya Arghya)", "चैती छठ (सन्ध्या अर्घ्य)") + (BIHAR, "Chaitra", "S", 6, "pradosh", "first", "first"),
    P("Mahavir Jayanti", "महावीर जयन्ती") + (P("Jain", "जैन समाज"), "Chaitra", "S", 13, "udaya", "first", "first"),
    P("Rang Panchami", "रंग पंचमी") + (P("MP, Maharashtra", "मध्य प्रदेश, महाराष्ट्र"), "Chaitra", "K", 5, "udaya", "first", "first"),
    P("Sheetala Ashtami (Basoda)", "शीतला अष्टमी (बसौड़ा)") + (P("UP, Rajasthan", "उत्तर प्रदेश, राजस्थान"), "Chaitra", "K", 8, "udaya", "first", "first"),
    P("Parshuram Jayanti", "परशुराम जयन्ती") + (ALL, "Vaishakha", "S", 3, "pradosh", "first", "first"),
    P("Basava Jayanti", "बसव जयन्ती") + (P("Karnataka", "कर्नाटक"), "Vaishakha", "S", 3, "udaya", "first", "first"),
    P("Shankaracharya Jayanti", "शंकराचार्य जयन्ती") + (ALL, "Vaishakha", "S", 5, "madhyahna", "first", "first"),
    P("Shani Jayanti", "शनि जयन्ती") + (ALL, "Jyeshtha", "K", 15, "udaya", "first", "first"),
    P("Vat Purnima Vrat", "वट पूर्णिमा व्रत") + (P("Maharashtra, Gujarat", "महाराष्ट्र, गुजरात"), "Jyeshtha", "S", 15, "udaya", "first", "first"),
    P("Kabir Jayanti", "कबीर जयन्ती") + (ALL, "Jyeshtha", "S", 15, "udaya", "first", "first"),
    P("Bahuda Yatra", "बाहुड़ा यात्रा") + (ODISHA, "Ashadha", "S", 10, "udaya", "first", "first"),
    P("Tulsidas Jayanti", "तुलसीदास जयन्ती") + (ALL, "Shravana", "S", 7, "udaya", "first", "first"),
    P("Narali Purnima", "नारली पूर्णिमा") + (P("Maharashtra coast", "महाराष्ट्र तट"), "Shravana", "S", 15, "udaya", "first", "first"),
    P("Hal Shashthi (Lalahi Chhath)", "हलषष्ठी (ललही छठ)") + (UP_BIHAR, "Bhadrapada", "K", 6, "udaya", "first", "first"),
    P("Pola / Pithori Amavasya", "पोला / पिठोरी अमावस्या") + (P("Maharashtra, Chhattisgarh", "महाराष्ट्र, छत्तीसगढ़"), "Bhadrapada", "K", 15, "udaya", "first", "first"),
    P("Nuakhai", "नुआखाई") + (ODISHA, "Bhadrapada", "S", 5, "udaya", "first", "first"),
    P("Jitiya (Jivitputrika Vrat)", "जितिया (जीवित्पुत्रिका व्रत)") + (BIHAR, "Ashwina", "K", 8, "udaya", "first", "first"),
    P("Mahalaya / Bathukamma begins", "महालया / बतुकम्मा आरम्भ") + (P("Bengal, Telangana", "बंगाल, तेलंगाना"), "Ashwina", "K", 15, "aparahna", "first", "first"),
    P("Durga Puja: Shashthi", "दुर्गा पूजा: षष्ठी") + (BENGAL, "Ashwina", "S", 6, "udaya", "first", "first"),
    P("Durga Puja: Maha Saptami", "दुर्गा पूजा: महासप्तमी") + (BENGAL, "Ashwina", "S", 7, "udaya", "first", "first"),
    P("Valmiki Jayanti", "वाल्मीकि जयन्ती") + (ALL, "Ashwina", "S", 15, "udaya", "first", "first"),
    P("Kali Puja", "काली पूजा") + (BENGAL, "Kartika", "K", 15, "nishita", "first", "first"),
    P("Chitragupta Puja", "चित्रगुप्त पूजा") + (UP_BIHAR, "Kartika", "S", 2, "aparahna", "first", "first"),
    P("Labh Panchami", "लाभ पंचमी") + (GUJ, "Kartika", "S", 5, "udaya", "first", "first"),
    P("Gopashtami", "गोपाष्टमी") + (ALL, "Kartika", "S", 8, "udaya", "first", "first"),
    P("Champa Shashthi", "चम्पा षष्ठी") + (P("Maharashtra, Karnataka", "महाराष्ट्र, कर्नाटक"), "Margashirsha", "S", 6, "udaya", "first", "first"),
    P("Gita Jayanti", "गीता जयन्ती") + (ALL, "Margashirsha", "S", 11, "udaya", "first", "first"),
    P("Sant Ravidas Jayanti", "संत रविदास जयन्ती") + (ALL, "Magha", "S", 15, "udaya", "first", "first"),
]

# Multi-day melas: (name, region, start (month, paksha, tithi), end: the same, or a main-engine festival slug)
TITHI_MELAS = [
    (P("Magh Mela, Prayagraj (Kalpavas)", "माघ मेला, प्रयागराज (कल्पवास)"), P("Prayagraj", "प्रयागराज"),
     ("Pausha", "S", 15), "maha-shivaratri"),
    (P("Pushkar Mela", "पुष्कर मेला"), P("Rajasthan", "राजस्थान"), ("Kartika", "S", 8), ("Kartika", "S", 15)),
]

# Sun-sign days: (en, hi, region, sankranti sign, day offset from the sankranti day)
SOLAR = [
    P("Bhogi", "भोगी") + (SOUTH, "Makar", -1),
    P("Thai Pongal", "थाई पोंगल") + (TAMIL, "Makar", 0),
    P("Magh Bihu", "माघ बिहू") + (ASSAM, "Makar", 0),
    P("Makaravilakku (Sabarimala)", "मकरविलक्कु (सबरीमला)") + (KERALA, "Makar", 0),
    P("Ganga Sagar Mela", "गंगासागर मेला") + (P("West Bengal", "पश्चिम बंगाल"), "Makar", 0),
    P("Mattu Pongal", "मट्टू पोंगल") + (TAMIL, "Makar", 1),
    P("Baisakhi", "बैसाखी") + (PUNJAB, "Mesh", 0),
    P("Vishu", "विषु") + (KERALA, "Mesh", 0),
    P("Puthandu (Tamil New Year)", "पुथांडु (तमिल नववर्ष)") + (TAMIL, "Mesh", 0),
    P("Bohag (Rongali) Bihu", "बोहाग (रोंगाली) बिहू") + (ASSAM, "Mesh", 0),
    P("Pana Sankranti", "पणा संक्रान्ति") + (ODISHA, "Mesh", 0),
    P("Pohela Boishakh (Bengali New Year)", "पोइला बोइशाख (बंगाली नववर्ष)") + (P("Bengal", "बंगाल"), "Mesh", 1),
    P("Jur Sital", "जुड़ शीतल") + (P("Mithila", "मिथिला"), "Mesh", 1),
    P("Raja Parba begins", "रज पर्व आरम्भ") + (ODISHA, "Mithun", -1),
    P("Ambubachi Mela (Kamakhya) begins", "अम्बुबाची मेला (कामाख्या) आरम्भ") + (ASSAM, "Mithun", 7),
    P("Aadi Perukku", "आडि पेरुक्कु") + (TAMIL, "Kark", 17),
    P("Vishwakarma Puja", "विश्वकर्मा पूजा") + (P("East India, industry", "पूर्वी भारत, कारखाने"), "Kanya", 0),
    P("Kati Bihu", "काति बिहू") + (ASSAM, "Tula", 0),
]

# Nakshatra at sunrise while the Sun is in a sign: (en, hi, region, sun sign, nakshatra index 0-26)
NAKSHATRA_DAYS = [
    P("Thai Pusam", "थाई पूसम") + (TAMIL, "Makar", 7),
    P("Attukal Pongala", "आट्टुकाल पोंगाला") + (KERALA, "Kumbh", 10),
    P("Panguni Uthiram", "पंगुनी उत्तिरम") + (TAMIL, "Meen", 11),
    P("Thrissur Pooram", "त्रिशूर पूरम") + (KERALA, "Mesh", 10),
    P("Vaikasi Visakam", "वैकासि विशाखम") + (TAMIL, "Vrishabh", 15),
    P("Onam (Thiruvonam)", "ओणम (तिरुवोणम)") + (KERALA, "Simha", 21),
    P("Karthigai Deepam", "कार्तिगै दीपम") + (TAMIL, "Vrishchik", 2),
    P("Arudra Darshan", "आरुद्रा दर्शन") + (TAMIL, "Dhanu", 5),
]
KOCHI = (9.93, 76.27)            # the southern nakshatra festivals are taken at a South Indian sunrise

# Fixed dates: (month, day, en, hi, region)
FIXED_REGIONAL = [
    (2, 19, "Chhatrapati Shivaji Maharaj Jayanti", "छत्रपति शिवाजी महाराज जयन्ती", MAHA),
    (5, 1, "Maharashtra Day / Gujarat Day", "महाराष्ट्र दिवस / गुजरात दिवस", P("Maharashtra, Gujarat", "महाराष्ट्र, गुजरात")),
]

# National and international days. Kept to days people in India actually mark.
DAYS = [
    (1, 1, "New Year (English)", "अंग्रेज़ी नववर्ष"),
    (1, 10, "World Hindi Day", "विश्व हिन्दी दिवस"),
    (1, 12, "National Youth Day (Vivekananda Jayanti)", "राष्ट्रीय युवा दिवस (विवेकानन्द जयन्ती)"),
    (1, 15, "Army Day", "थल सेना दिवस"),
    (1, 23, "Parakram Diwas (Netaji Jayanti)", "पराक्रम दिवस (नेताजी जयन्ती)"),
    (1, 24, "National Girl Child Day", "राष्ट्रीय बालिका दिवस"),
    (1, 25, "National Voters' Day", "राष्ट्रीय मतदाता दिवस"),
    (1, 30, "Martyrs' Day (Gandhi Punyatithi)", "शहीद दिवस (गांधी पुण्यतिथि)"),
    (2, 21, "International Mother Language Day", "अन्तरराष्ट्रीय मातृभाषा दिवस"),
    (2, 28, "National Science Day", "राष्ट्रीय विज्ञान दिवस"),
    (3, 8, "International Women's Day", "अन्तरराष्ट्रीय महिला दिवस"),
    (3, 22, "World Water Day", "विश्व जल दिवस"),
    (3, 23, "Shaheed Diwas (Bhagat Singh, Rajguru, Sukhdev)", "शहीद दिवस (भगत सिंह, राजगुरु, सुखदेव)"),
    (4, 7, "World Health Day", "विश्व स्वास्थ्य दिवस"),
    (4, 14, "Ambedkar Jayanti", "अम्बेडकर जयन्ती"),
    (4, 22, "Earth Day", "पृथ्वी दिवस"),
    (5, 1, "Labour Day", "मज़दूर दिवस"),
    (5, 11, "National Technology Day", "राष्ट्रीय प्रौद्योगिकी दिवस"),
    (5, 31, "World No Tobacco Day", "विश्व तम्बाकू निषेध दिवस"),
    (6, 5, "World Environment Day", "विश्व पर्यावरण दिवस"),
    (6, 21, "International Yoga Day", "अन्तरराष्ट्रीय योग दिवस"),
    (7, 1, "National Doctors' Day", "राष्ट्रीय चिकित्सक दिवस"),
    (7, 26, "Kargil Vijay Diwas", "कारगिल विजय दिवस"),
    (8, 7, "National Handloom Day", "राष्ट्रीय हथकरघा दिवस"),
    (8, 29, "National Sports Day", "राष्ट्रीय खेल दिवस"),
    (9, 5, "Teachers' Day", "शिक्षक दिवस"),
    (9, 8, "International Literacy Day", "अन्तरराष्ट्रीय साक्षरता दिवस"),
    (9, 14, "Hindi Diwas", "हिन्दी दिवस"),
    (10, 1, "International Day of Older Persons", "अन्तरराष्ट्रीय वृद्धजन दिवस"),
    (10, 2, "Lal Bahadur Shastri Jayanti", "लाल बहादुर शास्त्री जयन्ती"),
    (10, 8, "Air Force Day", "वायु सेना दिवस"),
    (10, 31, "Rashtriya Ekta Diwas (Sardar Patel Jayanti)", "राष्ट्रीय एकता दिवस (सरदार पटेल जयन्ती)"),
    (11, 14, "Children's Day", "बाल दिवस"),
    (11, 26, "Constitution Day", "संविधान दिवस"),
    (12, 4, "Navy Day", "नौसेना दिवस"),
    (12, 7, "Armed Forces Flag Day", "सशस्त्र सेना झण्डा दिवस"),
    (12, 23, "Kisan Diwas", "किसान दिवस"),
]

# Central government gazetted holidays (Delhi/New Delhi offices). DoPT O.M. No. 12/2/2023-JCA, 16 July 2026.
# Moon-sighting dates (Eid, Muharram, Milad) may move by a day. Add each year's list when DoPT issues it.
HOLIDAYS = {
    2027: [
        ("2027-01-26", "Republic Day", "गणतन्त्र दिवस"),
        ("2027-03-10", "Id-ul-Fitr", "ईद-उल-फ़ित्र"),
        ("2027-03-23", "Holi", "होली"),
        ("2027-03-26", "Good Friday", "गुड फ्राइडे"),
        ("2027-04-15", "Ram Navami", "राम नवमी"),
        ("2027-04-19", "Mahavir Jayanti", "महावीर जयन्ती"),
        ("2027-05-17", "Id-ul-Zuha (Bakrid)", "ईद-उल-ज़ुहा (बकरीद)"),
        ("2027-05-20", "Buddha Purnima", "बुद्ध पूर्णिमा"),
        ("2027-06-16", "Muharram", "मुहर्रम"),
        ("2027-08-15", "Independence Day", "स्वतन्त्रता दिवस"),
        ("2027-08-15", "Milad-un-Nabi (Id-e-Milad)", "मिलाद-उन-नबी (ईद-ए-मिलाद)"),
        ("2027-08-25", "Janmashtami (Vaishnav)", "जन्माष्टमी (वैष्णव)"),
        ("2027-10-02", "Mahatma Gandhi Jayanti", "महात्मा गांधी जयन्ती"),
        ("2027-10-09", "Dussehra (Vijaya Dashami)", "दशहरा (विजयादशमी)"),
        ("2027-10-29", "Diwali (Deepavali)", "दीपावली"),
        ("2027-11-14", "Guru Nanak Jayanti", "गुरु नानक जयन्ती"),
        ("2027-12-25", "Christmas", "क्रिसमस"),
    ],
}
FIXED_HOLIDAYS = [(1, 26, "Republic Day", "गणतन्त्र दिवस"), (8, 15, "Independence Day", "स्वतन्त्रता दिवस"),
                  (10, 2, "Mahatma Gandhi Jayanti", "महात्मा गांधी जयन्ती"), (12, 25, "Christmas", "क्रिसमस")]


def _row(d, name, region=None, kind="regional", end=None):
    return {"date": d, "end": end, "name": name, "region": region, "kind": kind}


def _sankranti_days(year):
    """{sign name: civil date of the sankranti day}, the main engine's punya-kaal rule."""
    by_name = {f["name"]: f["date"] for f in fc.compute_festivals(year) if f["category"] == "Sankranti"}
    signs = ["Mesh", "Vrishabh", "Mithun", "Kark", "Simha", "Kanya", "Tula", "Vrishchik", "Dhanu", "Makar", "Kumbh", "Meen"]
    out = {}
    for sign in signs:
        name = fc.SANKRANTI_NAMES.get(sign, f"{sign} Sankranti")
        if name in by_name:
            out[sign] = by_name[name]
    return out


def _tithi_date(table, masa, pak, n, kaal="udaya", both="first", none="first"):
    idx = fc.T(pak, n)
    return [fc.resolve_day(t["start"], t["end"], kaal, both, none)
            for t in table if t["n"] == idx and t["masa"] == masa and not t["adhik"]]


def _nakshatra_day(year, sign, nak, sun_rows):
    """First day (South Indian sunrise) with ``nak`` at sunrise while the Sun is in ``sign``."""
    import pytz
    tz = pytz.timezone("Asia/Kolkata")
    out = []
    for s in sun_rows:
        if s.name != sign:
            continue
        a, b = fc._local(s.start_utc).date(), fc._local(s.end_utc).date()
        naks = ps.find_events("nakshatra", a, b, tz="Asia/Kolkata", number=nak)
        for e in naks:
            d = fc._local(e.start_utc).date()
            while d <= fc._local(e.end_utc).date():
                sr, _ = pe.sun_times(d, *KOCHI, tz)
                sr_utc = sr.astimezone(pytz.utc).replace(tzinfo=None)
                if e.start_utc <= sr_utc < e.end_utc and s.start_utc <= sr_utc < s.end_utc:
                    out.append(d)
                    break
                d += timedelta(days=1)
            if out and out[-1].year == year:
                break
    return [d for d in out if d.year == year][:1]


@lru_cache(maxsize=8)
def regional(year):
    table = fc._tithi_table(year)
    out = []
    for en, hi, region, masa, pak, n, kaal, both, none in TITHI:
        for d in _tithi_date(table, masa, pak, n, kaal, both, none):
            if d.year == year:
                out.append(_row(d, (en, hi), region))
    main = fc.compute_festivals(year) + fc.compute_festivals(year + 1)
    for name, region, (m0, p0, n0), end in TITHI_MELAS:
        for a in _tithi_date(table, m0, p0, n0):
            cand = ([f["date"] for f in main if f["slug"] == end] if isinstance(end, str)
                    else _tithi_date(table, *end))
            ends = [b for b in cand if 0 < (b - a).days < 60]
            if ends and (a.year == year or ends[0].year == year):
                out.append(_row(a, name, region, "mela", ends[0]))
    sank = _sankranti_days(year)
    for en, hi, region, sign, off in SOLAR:
        if sign in sank:
            d = sank[sign] + timedelta(days=off)
            if d.year == year:
                out.append(_row(d, (en, hi), region))
    sun_rows = ps.find_events("sun_sign", date(year - 1, 12, 1), date(year, 12, 31), tz="Asia/Kolkata")
    for en, hi, region, sign, nak in NAKSHATRA_DAYS:
        for d in _nakshatra_day(year, sign, nak, sun_rows):
            out.append(_row(d, (en, hi), region))
    for m, dd, en, hi, region in FIXED_REGIONAL:
        out.append(_row(date(year, m, dd), (en, hi), region))
    # Varalakshmi Vratam: the Friday before Shravana Purnima
    for p in _tithi_date(table, "Shravana", "S", 15):
        d = p - timedelta(days=(p.weekday() - 4) % 7 or 7)
        if d.year == year:
            out.append(_row(d, P("Varalakshmi Vratam", "वरलक्ष्मी व्रतम्"), SOUTH))
    out += _kumbh(year)
    return sorted(out, key=lambda r: r["date"])


def _kumbh(year):
    from . import kumbh
    out = []
    for m in kumbh.MELAS:
        if m["status"] == "expected":
            continue
        if m["start"].year == year or m["end"].year == year or m["start"].year < year < m["end"].year:
            if m["start"].year == year:
                out.append(_row(m["start"], m["title"], m["site_info"]["name"] if "site_info" in m
                                else kumbh.SITES[m["site"]]["name"], "mela", m["end"]))
        for s in m["snans"]:
            if s["date"].year == year:
                name = (f"{kumbh.SITES[m['site']]['name'][0]} Kumbh: {s['name'][0]}",
                        f"{kumbh.SITES[m['site']]['name'][1]} कुम्भ: {s['name'][1]}")
                out.append(_row(s["date"], name, None, "mela" if s["amrit"] else "snan"))
                out[-1]["amrit"] = s["amrit"]
    return out


@lru_cache(maxsize=8)
def holidays(year):
    if year in HOLIDAYS:
        rows = [(date.fromisoformat(d), en, hi) for d, en, hi in HOLIDAYS[year]]
    else:
        rows = [(date(year, m, d), en, hi) for m, d, en, hi in FIXED_HOLIDAYS]
    return [_row(d, (en, hi), None, "holiday") for d, en, hi in rows]


def _nth_weekday(year, month, weekday, n):
    days = [d for d in calendar.Calendar().itermonthdates(year, month) if d.month == month and d.weekday() == weekday]
    return days[n - 1]


@lru_cache(maxsize=8)
def days(year):
    official = {r["date"] for r in holidays(year)}
    out = [_row(date(year, m, d), (en, hi), None, "day") for m, d, en, hi in DAYS
           if not (date(year, m, d) in official and en.split(" (")[0] in {"Mahatma Gandhi Jayanti"})]
    out.append(_row(_nth_weekday(year, 5, 6, 2), P("Mother's Day", "मातृ दिवस"), None, "day"))
    out.append(_row(_nth_weekday(year, 6, 6, 3), P("Father's Day", "पितृ दिवस"), None, "day"))
    return sorted(out, key=lambda r: r["date"])


def for_month(year, month):
    """All extra rows touching the month: (regional + melas, holidays, days)."""
    first = date(year, month, 1)
    last = date(year, month, calendar.monthrange(year, month)[1])

    def touch(r):
        return r["date"] <= last and (r["end"] or r["date"]) >= first
    return ([r for r in regional(year) if touch(r)], [r for r in holidays(year) if touch(r)],
            [r for r in days(year) if touch(r)])
