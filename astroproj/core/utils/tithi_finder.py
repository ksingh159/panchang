# core/utils/tithi_finder.py
"""
Shraddh tithi and tithi birthday (/shraddh-tithi/, /tithi-janmdin/).

    tithi_at(moment)             the tithi running at a moment (Varanasi panchang): index, paksha, purnimanta and
                                 amanta month, adhik flag
    yearly(info, kind, start)    the coming dates of the same tithi in the same lunar month:
                                 kind "shraddh"  - the day the tithi covers the afternoon (aparahna-vyapini, the
                                                   rule for ekoddishta / annual shraddh), the larger share if both
                                 kind "birthday" - the day the tithi is current at sunrise (udaya tithi)
    pitru_paksha(info, start)    the Mahalaya (Pitru Paksha) shraddh date for that tithi each year

A death or birth in an adhik (extra) month is counted in the ordinary month of the same name, as is customary.
Tithi moments are the same everywhere; the day each one falls on is worked out from the chosen city's own sunrise
and sunset (the afternoon is the fourth fifth of the day).
"""
from datetime import date, datetime, timedelta

import pytz

from . import festival_calculations as fc
from . import panchang_engine as pe
from .constants import TITHI_NAMES

TZ = pytz.timezone("Asia/Kolkata")
TITHI_HI = ["प्रतिपदा", "द्वितीया", "तृतीया", "चतुर्थी", "पंचमी", "षष्ठी", "सप्तमी", "अष्टमी", "नवमी", "दशमी",
            "एकादशी", "द्वादशी", "त्रयोदशी", "चतुर्दशी"]
MIN_YEAR, MAX_YEAR = 1900, 2100


def tithi_name(n):
    """(English, Hindi) for a 0-based tithi index, with the paksha."""
    k = n % 15
    if n == 14:
        return "Purnima", "पूर्णिमा"
    if n == 29:
        return "Amavasya", "अमावस्या"
    paksha = ("Shukla", "शुक्ल") if n < 15 else ("Krishna", "कृष्ण")
    return f"{paksha[0]} {TITHI_NAMES[k]}", f"{paksha[1]} {TITHI_HI[k]}"


def tithi_at(moment):
    """The tithi row (festival_calculations._tithi_table) running at an aware datetime, or None."""
    for t in fc._tithi_table(moment.year):
        if t["start"] <= moment < t["end"]:
            return t
    return None


def _occurrences(info, year):
    return [t for t in fc._tithi_table(year)
            if t["n"] == info["n"] and t["masa"] == info["masa"] and not t["adhik"]]


def resolve(t0, t1, kind, place):
    """Local date for a tithi [t0, t1): "shraddh" - the larger share of the afternoon (aparahna, 3/5-4/5 of the day);
    "birthday" - the tithi at sunrise. If it touches neither day's window, the day it begins."""
    tz = pytz.timezone(place["tz"])
    a, b = t0.astimezone(tz), t1.astimezone(tz)
    best, best_cover = a.date(), 0
    d = a.date()
    while d <= b.date():
        sr, ss = pe.sun_times(d, place["lat"], place["lon"], tz)
        if sr and ss:
            if kind == "birthday":
                if a <= sr < b:
                    return d
            else:
                w0, w1 = sr + (ss - sr) * 3 / 5, sr + (ss - sr) * 4 / 5
                cover = (min(b, w1) - max(a, w0)).total_seconds()
                if cover > best_cover:
                    best, best_cover = d, cover
        d += timedelta(days=1)
    return best


def yearly(info, kind, start, place, count=5):
    out, seen = [], set()
    for y in range(start.year, min(start.year + count + 2, MAX_YEAR)):
        for t in _occurrences(info, y):
            d = resolve(t["start"], t["end"], kind, place)
            if d >= start and d not in seen:
                seen.add(d)
                out.append({"date": d, "starts": t["start"], "ends": t["end"]})
    out.sort(key=lambda r: r["date"])
    return out[:count]


def pitru_paksha(info, start, place, count=5):
    """Mahalaya shraddh: the same tithi number in Ashwin Krishna (Purnima: Bhadrapada Purnima; Amavasya: Sarva Pitru)."""
    n = info["n"]
    target = ("Bhadrapada", 14) if n == 14 else ("Ashwina", 15 + (n % 15))   # Purnima -> Bhadrapada Purnima
    out, seen = [], set()
    for y in range(start.year, min(start.year + count + 2, MAX_YEAR)):
        for t in fc._tithi_table(y):
            if t["n"] == target[1] and t["masa"] == target[0] and not t["adhik"]:
                d = resolve(t["start"], t["end"], "shraddh", place)
                if d >= start and d not in seen:
                    seen.add(d)
                    out.append(d)
    return sorted(out)[:count]


def find(day, at_time=None, kind="shraddh", today=None, place=None):
    """Everything the page shows, or None if the date is out of range. place: {"lat", "lon", "tz", "name"}."""
    if not (MIN_YEAR <= day.year <= MAX_YEAR):
        return None
    place = place or {"lat": fc.VARANASI["lat"], "lon": fc.VARANASI["lon"], "tz": fc.VARANASI["tz"], "name": "Varanasi"}
    tz = pytz.timezone(place["tz"])
    moment = tz.localize(datetime.combine(day, at_time or datetime.strptime("12:00", "%H:%M").time()))
    info = tithi_at(moment.astimezone(TZ))
    if info is None:
        return None
    today = today or date.today()
    return {
        "moment": moment, "tithi": tithi_name(info["n"]), "n": info["n"],
        "masa": info["masa"], "amanta": info["amanta"], "adhik": info["adhik"],
        "starts": info["start"].astimezone(tz), "ends": info["end"].astimezone(tz), "place": place,
        "dates": yearly(info, kind, today, place),
        "pitru": pitru_paksha(info, today, place) if kind == "shraddh" else [],
    }
