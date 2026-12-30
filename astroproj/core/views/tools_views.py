# core/views/tools_views.py
"""
Pages that help a visitor use the panchang day to day:

    /mera-panchang/                    the visitor's own quick-reference page: they choose which cards show, and in
                                       what order (kept on their phone, no login)
    /api/naam-rashi/?name=             Moon sign and nakshatra from the first syllable of a name (Chandra/Tara bal)
    /vrat-calendar.ics                 every Ekadashi, Pradosh, Purnima, Amavasya... for the next year, as a calendar
                                       feed a phone can subscribe to (updates itself)
    /festivals/<year>/<slug>/remind.ics   one festival as a calendar event with a reminder the evening before
"""
from datetime import date, datetime, timedelta

import pytz
from django.core.cache import cache
from django.http import Http404, HttpResponse, JsonResponse
from django.shortcuts import render
from django.urls import reverse

from .seo_views import _day_label, _hindi, _today
from .user_views import rate_limit

IST = pytz.timezone("Asia/Kolkata")

# (key, English, Hindi) - the cards of /mera-panchang/, in their default order; DEFAULT_ON are shown at first
CARDS = [
    ("abhi", "Right now", "अभी"),
    ("verdict", "Today in plain words", "आज का दिन, सीधी बात में"),
    ("basics", "Tithi, nakshatra, yoga, karana", "तिथि, नक्षत्र, योग, करण"),
    ("kaal", "Rahu Kaal, Gulika, Yamaganda", "राहुकाल, गुलिक, यमगण्ड"),
    ("muhurat", "Today's muhurat", "आज के मुहूर्त"),
    ("vrat", "Next vrat dates", "अगले व्रत"),
    ("festivals", "Festivals in the next 30 days", "अगले 30 दिनों के त्योहार"),
    ("bal", "My Chandra bal and Tara bal", "मेरा चन्द्र बल और तारा बल"),
    ("sun", "Sunrise, sunset, moonrise", "सूर्योदय, सूर्यास्त, चन्द्रोदय"),
    ("shool", "Disha Shool (travel direction)", "दिशा शूल (यात्रा की दिशा)"),
    ("chog", "Today's choghadiya", "आज का चौघड़िया"),
    ("ishtkaal", "Ishtkaal clock and Samvat", "इष्टकाल घड़ी और संवत्"),
    ("gyaan", "Aaj ka gyaan", "आज का ज्ञान"),
    ("dos", "What to do today: good for, buy, wear", "आज क्या करें: किस काम के लिए शुभ, क्या खरीदें, क्या पहनें"),
    ("yogas", "Special yogas today", "आज के विशेष योग"),
    ("unfav", "Unfavourable periods ahead (Kharmas, Panchak, Bhadra)", "आगे के वर्जित काल (खरमास, पंचक, भद्रा)"),
    ("shani", "Sade Sati and Dhaiya", "साढ़ेसाती और ढैया"),
    ("diet", "Aaj ka aahaar (diet)", "आज का आहार"),
]
DEFAULT_ON = ["abhi", "verdict", "basics", "kaal", "muhurat", "vrat", "festivals"]

# Monthly vrats shown on the "next vrat" card: (match, English, Hindi)
VRAT_KINDS = [
    ("cat:Ekadashi", "Ekadashi", "एकादशी"), ("pradosh-vrat", "Pradosh", "प्रदोष"),
    ("sankashti-chaturthi", "Sankashti Chaturthi", "संकष्टी चतुर्थी"), ("vinayaka-chaturthi", "Vinayaka Chaturthi", "विनायक चतुर्थी"),
    ("masik-shivaratri", "Masik Shivaratri", "मासिक शिवरात्रि"), ("masik-durgashtami", "Masik Durgashtami", "मासिक दुर्गाष्टमी"),
    ("purnima", "Purnima", "पूर्णिमा"), ("amavasya", "Amavasya", "अमावस्या"),
]
WEEKDAYS_HI = ["सोमवार", "मंगलवार", "बुधवार", "गुरुवार", "शुक्रवार", "शनिवार", "रविवार"]


def _place_and_day(request):
    """The visitor's city (picked, saved, else Varanasi) and its panchang for today."""
    from ..utils import aaj_panchang as ap
    from ..utils import user_city
    place = user_city.picked(request) or user_city.saved(request)
    if place and not user_city.is_default(place):
        lat, lon, tz, name = place
        p = {"key": "custom", "name": (name, name), "query": name, "lat": lat, "lon": lon, "tz": tz}
        return p, ap.city_day(p, _today(tz)), _today(tz)
    snap = ap.today_snapshot()
    c = snap["cities"][0]
    return c, c, snap["date"]


def next_vrats(d, days=40):
    from ..utils import festival_calculations as fc
    from ..utils.festival_names_hi import hindi_name
    rows = fc.get_festivals_between(d, d + timedelta(days=days))
    out = []
    for match, en, hi in VRAT_KINDS:
        hit = next((f for f in rows if (f["category"] == match[4:] if match.startswith("cat:") else f["slug"] == match)), None)
        if hit:
            out.append({"kind": (en, hi), "name": (hit["name"], hindi_name(hit["name"])), "date": hit["date"],
                        "slug": hit["slug"], "year": hit["date"].year, "days": (hit["date"] - d).days})
    return sorted(out, key=lambda r: r["date"])


def moon_today(d, tz):
    """Moon sign and nakshatra spans touching local date d: [[index, start ts, end ts]] for the Chandra/Tara bal card."""
    from ..utils import panchang_store as ps
    out = {}
    for kind in ("moon_sign", "nakshatra"):
        out[kind] = [[r.number, int(ps.as_local(r, tz)["start"].timestamp()), int(ps.as_local(r, tz)["end"].timestamp())]
                     for r in ps.find_events(kind, d, d + timedelta(days=1), tz=tz)]
    return out


def mera_panchang(request):
    from ..utils import aaj_panchang as ap
    from ..utils import abhi, day_periods
    from ..utils import festival_calculations as fc
    from ..utils.constants import NAKSHATRA_NAMES, ZODIAC_SIGNS
    from ..utils.festival_names_hi import hindi_name
    from ..utils.muhurat import TARA_NAMES
    from ..templatetags.vp import t as vp_t
    from django.utils import translation
    place, city, d = _place_and_day(request)
    hindi = _hindi(request)
    snap = ap.today_snapshot()
    if place is city:                                 # Varanasi: the morning's stored diet
        diet = snap["diet"]
    else:
        key = f"mera-diet:v1:{d.isoformat()}:{place['lat']:.3f}:{place['lon']:.3f}"
        diet = cache.get(key)
        if diet is None:
            diet = ap._diet(d, place)
            cache.set(key, diet, 6 * 3600)
    festivals = [f for f in fc.get_festivals_between(d, d + timedelta(days=30)) if f["importance"] == "high"]
    for f in festivals:
        f["name_hi"] = hindi_name(f["name"])
    with translation.override("hi"):
        rashi_hi = [vp_t(x) for x in ZODIAC_SIGNS]
        nak_hi = [vp_t(x) for x in NAKSHATRA_NAMES]
    return render(request, "tools/mera_panchang.html", {
        "c": city, "first": city, "d": d, "d_label": _day_label(d, hindi), "place_name": city["name"][1 if hindi else 0],
        "weekday_hi": WEEKDAYS_HI[d.weekday()],
        "abhi": abhi.windows(city, place), "verdict": abhi.verdict(city),
        "status_card": abhi.status_card(city, d, fc.get_festivals_for_day(d)),
        "periods": day_periods.cached(place, d), "vrats": next_vrats(d), "festivals": festivals,
        "cards": CARDS, "default_on": DEFAULT_ON, "T": ap.TEXT,
        "moon": moon_today(d, city["tz"]),
        "bal_names": {"rashi": [list(x) for x in zip(ZODIAC_SIGNS, rashi_hi)],
                      "nak": [list(x) for x in zip(NAKSHATRA_NAMES, nak_hi)],
                      "tara": TARA_NAMES},
        "city": city["name"][0], "timezone": city["tz"],
        "good_groups": ap._good_groups([city]), "year": d.year,
        "unfavourable": snap["unfavourable"], "bhadra": snap["bhadra"], "shani": snap["shani"],
        "diet": diet["hi" if hindi else "en"],
    })


@rate_limit("naam-rashi", 60, methods=("GET",))
def naam_rashi(request):
    from ..utils import namakshar
    from ..utils.constants import NAKSHATRA_NAMES, ZODIAC_SIGNS
    r = namakshar.from_name((request.GET.get("name") or "")[:40])
    if not r:
        return JsonResponse({"ok": False})
    return JsonResponse({"ok": True, "nak": NAKSHATRA_NAMES.index(r["nakshatra"]), "rashi": ZODIAC_SIGNS.index(r["rashi"]),
                         "pada": r["pada"], "syllable": r["syllable"]})


# ---------------------------------------------------------------------------
# Calendar files (reminders without an account or an app)
# ---------------------------------------------------------------------------

def _ics_escape(text):
    return str(text).replace("\\", "\\\\").replace(",", "\\,").replace(";", "\\;").replace("\n", "\\n")


def _ics_event(uid, d, title, desc, url):
    stamp = datetime.utcnow().strftime("%Y%m%dT%H%M%SZ")
    return "\r\n".join([
        "BEGIN:VEVENT", f"UID:{uid}@varanasipanchang.com", f"DTSTAMP:{stamp}",
        f"DTSTART;VALUE=DATE:{d:%Y%m%d}", f"DTEND;VALUE=DATE:{d + timedelta(days=1):%Y%m%d}",
        f"SUMMARY:{_ics_escape(title)}", f"DESCRIPTION:{_ics_escape(desc)}", f"URL:{url}",
        "TRANSP:TRANSPARENT",
        # the evening before at 18:00 (an all-day event starts at midnight: -6 hours)
        "BEGIN:VALARM", "ACTION:DISPLAY", f"DESCRIPTION:{_ics_escape(title)}", "TRIGGER:-PT6H", "END:VALARM",
        "END:VEVENT",
    ])


def _ics(name, events):
    body = "\r\n".join(["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Varanasi Panchang//vrat//HI", "CALSCALE:GREGORIAN",
                        "METHOD:PUBLISH", f"X-WR-CALNAME:{_ics_escape(name)}", "X-WR-TIMEZONE:Asia/Kolkata",
                        "REFRESH-INTERVAL;VALUE=DURATION:P1D", "X-PUBLISHED-TTL:P1D", *events, "END:VCALENDAR"]) + "\r\n"
    return HttpResponse(body, content_type="text/calendar; charset=utf-8")


def vrat_calendar_ics(request):
    """Monthly vrats and the major festivals for the next 13 months (Kashi rules), cached for the day."""
    from ..utils import aaj_panchang as ap
    from ..utils import festival_calculations as fc
    from ..utils.festival_names_hi import hindi_name
    hindi = request.GET.get("lang") == "hi"
    d = ap.today_ist()
    key = f"vrat-ics:v1:{d.isoformat()}:{'hi' if hindi else 'en'}"
    body = cache.get(key)
    if body is None:
        base = request.build_absolute_uri("/").rstrip("/")
        events = []
        for f in fc.get_festivals_between(d - timedelta(days=7), d + timedelta(days=400)):
            if f["category"] in ("Period", "Regional Festival") or (f["importance"] != "high" and f["category"] not in
                                                                   ("Ekadashi", "Vrat", "Purnima", "Amavasya")):
                continue
            title = hindi_name(f["name"]) if hindi else f["name"]
            url = base + (("/hi" if hindi else "") + reverse("festival_detail", args=[f["date"].year, f["slug"]]))
            events.append(_ics_event(f"{f['slug']}-{f['date']:%Y%m%d}", f["date"], title,
                                     f"{f.get('note', '')} {url}".strip(), url))
        body = _ics("Vrat aur Tyohar (Varanasi Panchang)" if not hindi else "व्रत और त्योहार (Varanasi Panchang)", events).content
        cache.set(key, body, 24 * 3600)
    resp = HttpResponse(body, content_type="text/calendar; charset=utf-8")
    resp["Content-Disposition"] = 'inline; filename="vrat-calendar.ics"'
    return resp


def festival_ics(request, year, slug):
    from ..utils import festival_calculations as fc
    from ..utils.festival_names_hi import hindi_name
    rows = [f for f in fc.compute_festivals(year) if f["slug"] == slug] if 1900 < year < 2200 else []
    if not rows:
        raise Http404("Unknown festival")
    hindi = request.GET.get("lang") == "hi"
    url = request.build_absolute_uri(("/hi" if hindi else "") + reverse("festival_detail", args=[year, slug]))
    events = [_ics_event(f"{slug}-{f['date']:%Y%m%d}", f["date"], hindi_name(f["name"]) if hindi else f["name"],
                         f"{f.get('note', '')} {url}".strip(), url) for f in rows]
    resp = _ics(rows[0]["name"], events)
    resp["Content-Disposition"] = f'attachment; filename="{slug}-{year}.ics"'
    return resp


def panchang_ganit(request):
    """/panchang-ganit/: drik ganit vs Surya Siddhanta, and our comparison with three Kashi panchangs."""
    return render(request, "static_pages/panchang_ganit.html", {})


def festival_next(request, slug):
    """/festivals/<slug>/: always the next (or running) date of a festival, so a link shared once keeps working
    every year. A temporary redirect to that year's page, which stays the page search engines index."""
    from django.shortcuts import redirect
    from ..utils import aaj_panchang as ap
    from ..utils import festival_calculations as fc
    if slug in fc.SUPPLEMENTARY_ARTICLES:
        from ..utils.festival_about import body_html
        return render(request, 'seo/festival_article.html', {
            'title': (fc.SUPPLEMENTARY_HINDI if request.LANGUAGE_CODE.startswith('hi') else fc.SUPPLEMENTARY_ARTICLES)[slug],
            'body': body_html(slug, request.LANGUAGE_CODE.startswith('hi')),
        })
    today = ap.today_ist()
    if any(event['slug'] == slug for event in fc.get_pilgrimage_windows_for_year(today.year)):
        return redirect('festival_detail', today.year, slug)
    for y in range(today.year, min(today.year + 6, 2201)):
        for f in fc.get_festival_by_slug(slug, y):
            if (f.get("end_date") or f["date"]) >= today:
                return redirect("festival_detail", y, slug)
    raise Http404("Festival not found")


# ---------------------------------------------------------------------------
# "Kya aaj ___ shubh hai?"
# ---------------------------------------------------------------------------

def shubh_check_hub(request):
    from ..utils import shubh_check as sc
    from .seo_views import user_location
    lat, lon, tz, city = user_location(request)
    d = _today(tz)
    place = {"key": "custom", "name": (city, city), "query": city, "lat": lat, "lon": lon, "tz": tz}
    rows = []
    for slug, (purpose, en, hi, _, _) in sc.ACTIVITIES.items():
        r = sc.check(slug, d, lat, lon, tz, place)
        rows.append({"slug": slug, "name": (en, hi), "ok": r["today"]["ok"] if purpose != "travel" else None,
                     "next": r["next"][0] if r["next"] else None})
    hindi = _hindi(request)
    return render(request, "tools/shubh_check_hub.html", {"rows": rows, "d": d, "d_label": _day_label(d, hindi),
                                                          "city": city, "timezone": tz})


def shubh_check(request, activity):
    from ..utils import shubh_check as sc
    from .seo_views import user_location
    if activity not in sc.ACTIVITIES:
        raise Http404("Unknown activity")
    purpose, en, hi, phrase_en, phrase_hi = sc.ACTIVITIES[activity]
    lat, lon, tz, city = user_location(request)
    d = _today(tz)
    place = {"key": "custom", "name": (city, city), "query": city, "lat": lat, "lon": lon, "tz": tz}
    r = sc.check(activity, d, lat, lon, tz, place)
    hindi = _hindi(request)
    rule = sc.rule_for(purpose) if purpose != "travel" else None
    return render(request, "tools/shubh_check.html", {
        "slug": activity, "purpose": purpose, "name": (en, hi), "phrase": (phrase_en, phrase_hi), "r": r,
        "rule_why": (rule["why"], sc.WHY_HI.get(purpose, "")) if rule else None,
        "d": d, "d_label": _day_label(d, hindi), "tomorrow_label": _day_label(d + timedelta(days=1), hindi),
        "city": city, "timezone": tz, "year": d.year,
        "others": [(s, a[1], a[2]) for s, a in sc.ACTIVITIES.items() if s != activity],
        "muhurat_link": purpose if purpose not in ("kshaur", "travel") else None,
        # an everyday matter like a haircut is "favourable" (anukool), not "auspicious" (shubh)
        "word": ("favourable", "अनुकूल") if purpose == "kshaur" else ("good", "शुभ"),
        "seo": sc.SEO[activity],
    })


# ---------------------------------------------------------------------------
# Shraddh tithi and tithi birthday
# ---------------------------------------------------------------------------

@rate_limit("tithi-finder", 30, methods=("GET",))
def tithi_finder(request, kind="shraddh"):
    from ..utils import tithi_finder as tf
    from ..utils import aaj_panchang as ap
    from .seo_views import user_location
    hindi = _hindi(request)
    lat, lon, tz, city = user_location(request)
    place = {"lat": lat, "lon": lon, "tz": tz, "name": city}
    result, error, picked, picked_time = None, None, request.GET.get("date", ""), request.GET.get("time", "")
    if picked:
        try:
            day = date.fromisoformat(picked)
            at = datetime.strptime(picked_time, "%H:%M").time() if picked_time else None
            result = tf.find(day, at, kind, _today(tz), place)
            if result is None:
                error = ("Please choose a date between 1900 and 2100.", "कृपया 1900 से 2100 के बीच की तारीख चुनें।")
        except ValueError:
            error = ("Please enter a valid date.", "कृपया सही तारीख लिखें।")
    return render(request, "tools/tithi_finder.html", {
        "kind": kind, "result": result, "error": error, "picked": picked, "picked_time": picked_time,
        "today": ap.today_ist(), "city": city, "timezone": tz,
    })
