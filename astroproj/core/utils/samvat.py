# core/utils/samvat.py
"""Era years and the old Indian clock (ghati, pal, vipal).

Vikram Samvat and Shaka both turn over on Chaitra Shukla Pratipada, the Hindu new year (the first day of Chaitra
Navratri, Gudi Padwa, Ugadi). Before that day in a Gregorian year the previous era year still runs:
  Vikram Samvat = Gregorian year + 57 from Chaitra Shukla Pratipada, else + 56
  Shaka         = Vikram Samvat - 135
  Kali (Yugabda)= Vikram Samvat + 3044

Time units, counted from sunrise (Ishtkaal) the way a printed panchang counts the day:
  1 day (sunrise to sunrise) = 60 ghati;  1 ghati = 60 pal = 24 minutes;  1 pal = 60 vipal = 24 seconds.
Dinmaan is the length of the day (sunrise to sunset) in these units.
"""
from datetime import date
from functools import lru_cache

SECONDS_PER_GHATI = 24 * 60
SECONDS_PER_PAL = 24
SECONDS_PER_VIPAL = 0.4


@lru_cache(maxsize=16)
def new_year(year):
    """Chaitra Shukla Pratipada (the Hindu new year) falling in Gregorian `year`, or None if not found."""
    from . import festival_calculations as fc
    rows = fc.get_festival_by_slug("chaitra-navratri", year)
    return min((r["date"] for r in rows), default=None)


def era_years(d: date):
    """{"vikram": 2083, "shaka": 1948} for local date d."""
    ny = new_year(d.year)
    vikram = d.year + (57 if ny is not None and d >= ny else 56)
    return {"vikram": vikram, "shaka": vikram - 135, "kali": vikram + 3044}


def ghati_pal(seconds):
    """(ghati, pal, vipal) for a span given in seconds."""
    seconds = max(0, seconds)
    ghati, rest = divmod(seconds, SECONDS_PER_GHATI)
    pal, rest = divmod(rest, SECONDS_PER_PAL)
    return int(ghati), int(pal), int(rest / SECONDS_PER_VIPAL)
