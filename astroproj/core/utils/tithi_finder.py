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
"""
from datetime import date, datetime, timedelta

import pytz

from . import festival_calculations as fc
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


def yearly(info, kind, start, count=5):
    kaal, both = ("aparahna", "max") if kind == "shraddh" else ("udaya", "first")
    out, seen = [], set()
    for y in range(start.year, min(start.year + count + 2, MAX_YEAR)):
        for t in _occurrences(info, y):
            d = fc.resolve_day(t["start"], t["end"], kaal, both, "first")
            if d >= start and d not in seen:
                seen.add(d)
                out.append({"date": d, "starts": t["start"], "ends": t["end"]})
    out.sort(key=lambda r: r["date"])
    return out[:count]


def pitru_paksha(info, start, count=5):
    """Mahalaya shraddh: the same tithi number in Ashwin Krishna (Purnima: Bhadrapada Purnima; Amavasya: Sarva Pitru)."""
    n = info["n"]
    target = ("Bhadrapada", 14) if n == 14 else ("Ashwina", 15 + (n % 15))   # Purnima -> Bhadrapada Purnima
    out, seen = [], set()
    for y in range(start.year, min(start.year + count + 2, MAX_YEAR)):
        for t in fc._tithi_table(y):
            if t["n"] == target[1] and t["masa"] == target[0] and not t["adhik"]:
                d = fc.resolve_day(t["start"], t["end"], "aparahna", "max", "first")
                if d >= start and d not in seen:
                    seen.add(d)
                    out.append(d)
    return sorted(out)[:count]


def find(day, at_time=None, kind="shraddh", today=None):
    """Everything the page shows, or None if the date is out of range."""
    if not (MIN_YEAR <= day.year <= MAX_YEAR):
        return None
    moment = TZ.localize(datetime.combine(day, at_time or datetime.strptime("12:00", "%H:%M").time()))
    info = tithi_at(moment)
    if info is None:
        return None
    today = today or date.today()
    return {
        "moment": moment, "tithi": tithi_name(info["n"]), "n": info["n"],
        "masa": info["masa"], "amanta": info["amanta"], "adhik": info["adhik"],
        "starts": info["start"], "ends": info["end"],
        "dates": yearly(info, kind, today),
        "pitru": pitru_paksha(info, today) if kind == "shraddh" else [],
    }
