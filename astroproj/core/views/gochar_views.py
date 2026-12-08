# core/views/gochar_views.py
"""
Yearly rashifal, gochar and Sade Sati pages (owner's request, 8 Dec 2026). Readings: core/utils/gochar_year.py.

    /rashifal/<year>/              Rashifal <year> for all 12 rashis
    /rashifal/<year>/<sign>/       one rashi's year: overview, Shani, Guru, Rahu-Ketu, areas, month by month
    /gochar/                       where the slow grahas are now, and the gochar pages
    /gochar/<shani|guru|rahu-ketu>/<year>/   one graha through a year, for every rashi
    /sade-sati/                    Sade Sati and Dhaiya checker (by rashi, or by birth date)
"""
from datetime import date

from django.http import Http404
from django.shortcuts import render

from ..utils import gochar_year as gy
from ..utils import rashifal as rf
from ..utils.seo_years import this_year


def _hindi(request):
    return (getattr(request, "LANGUAGE_CODE", "") or "").startswith("hi")


def _year(value):
    try:
        y = int(value)
    except (TypeError, ValueError):
        raise Http404("Year not found")
    if not (gy.YEAR_MIN <= y <= gy.YEAR_MAX):
        raise Http404("Year out of range")
    return y


def _indexed(year):
    """Yearly readings are indexed for this year and the next two (older and far-off years stay reachable, noindex)."""
    t = this_year()
    return t <= year <= t + 2 or (year == t - 1 and date.today().month == 1)


def _years_around(year):
    t = this_year()
    return [y for y in range(t, t + 3) if gy.YEAR_MIN <= y <= gy.YEAR_MAX]


def rashifal_year(request, year):
    """/rashifal/<year>/: the year for all 12 rashis."""
    year = _year(year)
    hindi = _hindi(request)
    readings = gy.all_readings(year)
    return render(request, "seo/rashifal_year.html", {
        "year": year, "readings": readings, "T": gy, "indexed": _indexed(year), "years": _years_around(year),
        "tone_label": TONE_LABEL, "hindi": hindi,
    })


TONE_LABEL = {"strong": ("Very supportive", "बहुत सहायक"), "good": ("Supportive", "सहायक"), "mixed": ("Mixed", "मिश्रित"),
              "demanding": ("Asks for patience", "धैर्य माँगता")}


def rashifal_year_sign(request, year, sign):
    """/rashifal/<year>/<sign>/: one rashi's year."""
    year = _year(year)
    if sign not in rf.SLUGS:
        raise Http404("Rashi not found")
    hindi = _hindi(request)
    r = gy.year_reading(rf.SLUGS.index(sign), year)
    i = 1 if hindi else 0
    return render(request, "seo/rashifal_year_sign.html", {
        "year": year, "r": r, "name": r["name"][i], "indexed": _indexed(year), "years": _years_around(year),
        "signs": [{"slug": s[0], "name": s[1], "symbol": s[4]} for s in rf.SIGNS], "tone_label": TONE_LABEL[r["tone"]],
        "hindi": hindi, "max_stars": range(5),
    })


def gochar_hub(request):
    """/gochar/: where Guru, Shani, Rahu and Ketu are now, and links to each year's gochar page."""
    t = this_year()
    years = [y for y in (t - 1, t, t + 1, t + 2) if gy.YEAR_MIN <= y <= gy.YEAR_MAX]
    return render(request, "seo/gochar_hub.html", {
        "now": gy.now_positions(), "years": years, "this_year": t, "hindi": _hindi(request),
        "pages": [("shani", gy.PNAME["Saturn"]), ("guru", gy.PNAME["Jupiter"]),
                  ("rahu-ketu", ("Rahu-Ketu", "राहु-केतु"))],
    })


def gochar_planet(request, planet, year):
    """/gochar/<shani|guru|rahu-ketu>/<year>/."""
    if planet not in gy.PAGES:
        raise Http404("Graha not found")
    year = _year(year)
    g = gy.gochar(planet, year)
    t = this_year()
    title = {"shani": ("Shani Gochar", "शनि गोचर"), "guru": ("Guru Gochar", "गुरु गोचर"),
             "rahu-ketu": ("Rahu Ketu Gochar", "राहु केतु गोचर")}[planet]
    return render(request, "seo/gochar_planet.html", {
        "g": g, "year": year, "planet": planet, "title": title, "hindi": _hindi(request),
        "indexed": t - 1 <= year <= t + 3, "years": [y for y in range(t - 1, t + 4) if gy.YEAR_MIN <= y <= gy.YEAR_MAX],
        "is_shani": planet == "shani", "is_nodes": planet == "rahu-ketu",
    })


def sade_sati(request):
    """/sade-sati/: Sade Sati and Dhaiya for a Moon sign (picked, or worked out from a birth date)."""
    hindi = _hindi(request)
    ctx = {"hindi": hindi, "signs": [{"i": n, "slug": s[0], "name": s[1], "western": s[2], "symbol": s[4]}
                                     for n, s in enumerate(rf.SIGNS)], "this_year": this_year()}
    rashi = request.GET.get("rashi", "")
    dob = request.GET.get("dob", "")
    tob = request.GET.get("tob", "")
    birth, moon, error, choices = None, None, None, None
    if rashi in rf.SLUGS:
        moon = rf.SLUGS.index(rashi)
    elif dob:
        try:
            birth = date.fromisoformat(dob)
            if not (1900 <= birth.year <= this_year()):
                raise ValueError
        except ValueError:
            error = ("Please enter a valid birth date.", "कृपया सही जन्म तिथि लिखें।")
        else:
            hh = mm = None
            if tob:
                try:
                    hh, mm = (int(x) for x in tob.split(":")[:2])
                    if not (0 <= hh < 24 and 0 <= mm < 60):
                        raise ValueError
                except ValueError:
                    hh = mm = None
            signs = gy.moon_sign_on(birth, hh, mm)
            if len(signs) == 1:
                moon = signs[0]
            else:
                choices = [ctx["signs"][s] for s in signs]
    if moon is not None:
        periods = gy.sade_sati_periods(moon, birth, 100 if birth else 80)
        ctx.update(moon=ctx["signs"][moon], periods=periods, running=[p for p in periods if p["running"]],
                   upcoming=next((p for p in periods if not p["running"] and not p["past"]), None), birth=birth)
    ctx.update(error=error, choices=choices, dob=dob, tob=tob, rashi=rashi, has_query=bool(rashi or dob))
    return render(request, "seo/sade_sati.html", ctx)


GRAHA_ORDER = ("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu")
GRAHA_NAME = {"Sun": ("Surya (Sun)", "सूर्य"), "Moon": ("Chandra (Moon)", "चन्द्र"), "Mars": ("Mangal (Mars)", "मंगल"),
              "Mercury": ("Budh (Mercury)", "बुध"), "Jupiter": ("Guru (Jupiter)", "गुरु"), "Venus": ("Shukra (Venus)", "शुक्र"),
              "Saturn": ("Shani (Saturn)", "शनि"), "Rahu": ("Rahu", "राहु"), "Ketu": ("Ketu", "केतु")}


def rashifal_method(request):
    """/rashifal/method/: how the daily, yearly and gochar readings are worked out. The rule tables are built from
    the engine's own constants (rashifal.GOOD and VEDHA), so the page cannot drift from what the code does."""
    rows = []
    for p in GRAHA_ORDER:
        good = sorted(rf.GOOD[p])
        rows.append({"name": GRAHA_NAME[p], "good": ", ".join(str(h) for h in good),
                     "vedha": ", ".join(f"{h}–{rf.VEDHA[p][h]}" for h in good if h in rf.VEDHA[p])})
    return render(request, "seo/rashifal_method.html", {"rows": rows, "hindi": _hindi(request), "this_year": this_year()})
