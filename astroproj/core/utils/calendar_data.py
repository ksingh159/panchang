# core/utils/calendar_data.py
"""
One month of the downloadable calendar for one place.

    month(year, m, place)   place = a cities.CITIES dict (or any {"key", "name", "lat", "lon", "tz"})

Per day, at that place: sunrise and sunset, the tithi and nakshatra at local sunrise (and when they end), the Moon
phase for the picture, purnimanta and amanta month, the Moon's sign, Panchak, Sankranti, grahan, the special yogas
(a "full day" flag when one covers sunrise to sunset), festivals (main engine, Kashi rules) and the extras
(regional festivals and melas, government holidays, national and international days).

Per month: the same things as lists with exact times, for the details page.
Times are in the place's own time zone. Festival dates follow Kashi (Indian) rules everywhere, as the site does.
"""
import calendar
from datetime import date, datetime, timedelta

import pytz
from django.core.cache import cache

from . import calendar_extras as ce
from . import festival_calculations as fc
from . import grahan
from . import muhurat as mu
from . import panchang_engine as pe
from . import panchang_store as ps

CACHE_VERSION = 2
GOOD_YOGAS = ("sarvartha-siddhi", "amrit-siddhi", "guru-pushya", "ravi-pushya")
YOGA_NAMES = {
    "sarvartha-siddhi": ("Sarvartha Siddhi", "सर्वार्थ सिद्धि"), "amrit-siddhi": ("Amrit Siddhi", "अमृत सिद्धि"),
    "guru-pushya": ("Guru Pushya", "गुरु पुष्य"), "ravi-pushya": ("Ravi Pushya", "रवि पुष्य"),
    "ravi-yoga": ("Ravi Yoga", "रवि योग"), "dwipushkar": ("Dwipushkar", "द्विपुष्कर"),
    "tripushkar": ("Tripushkar", "त्रिपुष्कर"),
}
RITU = {"Vasanta": ("Vasant", "वसन्त"), "Grishma": ("Grishma", "ग्रीष्म"), "Varsha": ("Varsha", "वर्षा"),
        "Sharad": ("Sharad", "शरद"), "Hemanta": ("Hemant", "हेमन्त"), "Shishira": ("Shishir", "शिशिर")}
SKIP = {"Period"}
PANCHAK_SIGNS = (10, 11)        # Moon in Kumbha, then Meena


def _at(events, t):
    for e in events:
        if e.start_utc <= t < e.end_utc:
            return e
    return None


def _u(dt):
    return dt.astimezone(pytz.utc).replace(tzinfo=None)


def compute(year, m, place):
    tz = pytz.timezone(place["tz"])
    lat, lon = float(place["lat"]), float(place["lon"])
    first = date(year, m, 1)
    last = date(year, m, calendar.monthrange(year, m)[1])
    span = (first - timedelta(days=2), last + timedelta(days=2))

    def loc(e_dt):
        return pytz.utc.localize(e_dt).astimezone(tz)

    tithis = ps.find_events("tithi", *span, tz=place["tz"])
    naks = ps.find_events("nakshatra", *span, tz=place["tz"])
    pakshas = ps.find_events("paksha", first - timedelta(days=20), last + timedelta(days=20), tz=place["tz"])
    moons = ps.find_events("moon_sign", *span, tz=place["tz"])
    suns = ps.find_events("sun_sign", first - timedelta(days=40), last + timedelta(days=2), tz=place["tz"])

    # month-level lists
    m_start = tz.localize(datetime.combine(first, datetime.min.time()))
    m_end = tz.localize(datetime.combine(last + timedelta(days=1), datetime.min.time()))
    sankranti = [{"sign": s.name, "at": loc(s.start_utc), "ritu": (s.extra or {}).get("ritu", "")}
                 for s in suns if m_start <= loc(s.start_utc) < m_end]
    moon_changes = [{"sign": e.name, "at": loc(e.start_utc)} for e in moons if m_start <= loc(e.start_utc) < m_end]
    panchak = []
    for e in moons:
        if e.number in PANCHAK_SIGNS:
            a, b = loc(e.start_utc), loc(e.end_utc)
            if panchak and abs((a - panchak[-1][1]).total_seconds()) < 60:
                panchak[-1] = (panchak[-1][0], b)
            else:
                panchak.append((a, b))
    panchak = [{"start": a, "end": b} for a, b in panchak if a < m_end and b > m_start]

    eclipses = []
    for e in grahan.eclipses_in_year(year):
        v = grahan.local_view(e, lat, lon, place["tz"])
        when = v.get("madhya") or pe.jd_to_local(e["jd"], tz)
        if first <= when.date() <= last:
            eclipses.append({"kind": e["kind"], "subtype": e["subtype"], "name": e["name_en"], "hindi": e["hindi"],
                             "date": when.date(), "view": v})

    yogas = []
    for y in mu.special_yogas(first, last, lat, lon, place["tz"]):
        if y["key"] in YOGA_NAMES:
            yogas.append({"key": y["key"], "date": y["date"], "start": y["start"], "end": y["end"],
                          "name": YOGA_NAMES[y["key"]], "good": y["key"] in GOOD_YOGAS})

    engine = [f for f in fc.get_festivals_for_year(year) if first <= f["date"] <= last]
    periods = [f for f in fc.get_carryover_periods(year) + fc.get_festivals_for_year(year)
               if f["category"] in SKIP and f["date"] <= last and (f.get("end_date") or f["date"]) >= first]
    regional, holidays, days_ = ce.for_month(year, m)

    def sun(d):
        sr, ss = pe.sun_times(d, lat, lon, tz)
        if sr is None:                          # polar day/night: never for our cities, but stay safe
            sr = tz.localize(datetime.combine(d, datetime.min.time())) + timedelta(hours=6)
            ss = sr + timedelta(hours=12)
        return sr, ss

    days, masas, ritus = [], [], []
    d = first
    next_sun = sun(first)
    while d <= last:
        sunrise, sunset = next_sun
        next_sun = sun(d + timedelta(days=1))
        t = _u(sunrise)
        ti, nk, pk, mn, sn = _at(tithis, t), _at(naks, t), _at(pakshas, t), _at(moons, t), _at(suns, t)
        num = ti.number + 1 if ti else 0
        pex = (pk.extra or {}) if pk else {}
        masa_p, masa_a = pex.get("masa_purnimanta", ""), pex.get("masa_amanta", "")
        if masa_p and (not masas or masas[-1] != (masa_p, masa_a)):
            masas.append((masa_p, masa_a))
        ritu = (sn.extra or {}).get("ritu", "") if sn else ""
        if ritu and ritu not in ritus:
            ritus.append(ritu)
        day_start = tz.localize(datetime.combine(d, datetime.min.time()))
        day_end = day_start + timedelta(days=1)
        fests = sorted((f for f in engine if f["date"] == d and f["category"] not in SKIP),
                       key=lambda f: (f["importance"] != "high", f["category"] != "Major Festival", f["name"]))
        dy = [y for y in yogas if y["start"] < day_end and y["end"] > day_start]
        full = [y for y in dy if y["good"] and y["start"] <= sunrise + timedelta(minutes=20) and y["end"] >= sunset]
        tithi_end = loc(ti.end_utc) if ti else None
        # kshaya: a tithi that starts after this sunrise and ends before the next, so no sunrise ever has it
        kshaya = None
        if ti:
            nxt = next((e for e in tithis if e.start_jd >= ti.end_jd - 1e-6), None)
            if nxt and loc(nxt.end_utc) < next_sun[0]:
                kshaya = {"name": nxt.name, "start": loc(nxt.start_utc), "end": loc(nxt.end_utc)}
        moonrise = pe.moonrise_on(d, lat, lon, tz)
        days.append({
            "date": d, "day": d.day, "weekday": (d.weekday() + 1) % 7,
            "sunrise": sunrise, "sunset": sunset, "moonrise": moonrise, "kshaya": kshaya,
            "tithi": ti.name if ti else "", "tithi_n": num, "tithi_no": num if num <= 15 else num - 15,
            "paksha": (ti.extra or {}).get("paksha", "") if ti else "",
            "tithi_end": tithi_end if tithi_end and tithi_end.date() <= d + timedelta(days=1) else None,
            "nakshatra": nk.name if nk else "", "nakshatra_end": loc(nk.end_utc) if nk else None,
            "masa": masa_p, "amanta": masa_a, "adhik_a": bool(pex.get("adhik")),
            "adhik_p": bool(pex.get("purnimanta_adhik", pex.get("adhik"))),
            "moon_sign": mn.name if mn else "", "ritu": ritu,
            "purnima": num == 15, "amavasya": num == 30, "ekadashi": num in (11, 26),
            "festivals": [{"name": f["name"], "slug": f["slug"], "category": f["category"],
                           "high": f["importance"] == "high"} for f in fests],
            "regional": [r for r in regional if r["date"] == d],
            "melas": [r for r in regional if r["end"] and r["date"] < d <= r["end"]],
            "holidays": [r for r in holidays if r["date"] == d],
            "days": [r for r in days_ if r["date"] == d],
            "sankranti": [s for s in sankranti if s["at"].date() == d],
            "moon_change": [c for c in moon_changes if c["at"].date() == d],
            "panchak": any(p["start"] < day_end and p["end"] > day_start for p in panchak),
            "grahan": [e for e in eclipses if e["date"] == d],
            "yogas": dy, "shubh": bool(full), "shubh_yogas": full,
        })
        d += timedelta(days=1)

    lead = days[0]["weekday"]
    cells = [None] * lead + days
    cells += [None] * (-len(cells) % 7)
    return {
        "year": year, "month": m, "place": {k: place[k] for k in ("key", "name", "lat", "lon", "tz") if k in place},
        "days": days, "weeks": [cells[i:i + 7] for i in range(0, len(cells), 7)],
        "masas": masas, "ritus": ritus, "sankranti": sankranti, "moon_changes": moon_changes, "panchak": panchak,
        "grahan": eclipses, "yogas": yogas, "regional": regional, "holidays": holidays, "intl_days": days_,
        "festivals": [f for f in engine if f["category"] not in SKIP],
        "periods": [{"name": p["name"], "start": p["date"], "end": p.get("end_date") or p["date"]} for p in periods],
    }


def _key(year, m, place):
    return f"calendar-data:v{CACHE_VERSION}:{fc.ENGINE_VERSION}:{year}-{m:02d}:{place['lat']:.3f},{place['lon']:.3f}:{place['tz']}"


def month(year, m, place):
    k = _key(year, m, place)
    data = cache.get(k)
    if data is None:
        data = compute(year, m, place)
        cache.set(k, data, 7 * 24 * 3600)
    return data
