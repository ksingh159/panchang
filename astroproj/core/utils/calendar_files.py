# core/utils/calendar_files.py
"""
Where a visitor's calendar PDF comes from.

The 42 site cities (x Hindi/English x purnimanta/amanta) are made once a year with
``manage.py build_calendar_pdfs`` and uploaded to Google Drive; their file ids live in core/data/calendar_drive.json
({"2027": {"mumbai:hi:amanta": "<drive file id>", ...}}). Those downloads are a redirect to Drive and cost the
server nothing. Any other town is made on our server the first time someone asks, then cached.
"""
import json
from functools import lru_cache
from pathlib import Path

from . import cities

DRIVE_FILE = Path(__file__).resolve().parent.parent / "data" / "calendar_drive.json"
SYSTEMS = ("purnimanta", "amanta")
# Cities whose own calendars name months the amanta way (Maharashtra, Gujarat, Karnataka): the form's default there
AMANTA_CITIES = {"mumbai", "pune", "nashik", "nagpur", "ahmedabad", "surat", "bengaluru"}


@lru_cache(maxsize=1)
def _drive():
    try:
        return json.loads(DRIVE_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def drive_key(key, hindi, system):
    return f"{key}:{'hi' if hindi else 'en'}:{system}"


def drive_url(year, key, hindi, system):
    """Direct-download link on Google Drive for a ready-made file, or None."""
    file_id = _drive().get(str(year), {}).get(drive_key(key, hindi, system))
    # drive.usercontent... is Drive's direct-download host: the file comes straight down, no Drive page in between
    return f"https://drive.usercontent.google.com/download?id={file_id}&export=download" if file_id else None


def default_system(key):
    return "amanta" if key in AMANTA_CITIES else "purnimanta"


def system_from(request, key):
    s = request.GET.get("months", "")
    return s if s in SYSTEMS else default_system(key)


def place_from(request):
    """(place dict, site city?) from ?city=<site city key>, or ?town / ?place_id for any other town.

    None when a town was asked for and could not be found."""
    key = (request.GET.get("city") or "").strip().lower()
    if key and key != "other" and cities.get(key):
        return cities.get(key), True
    town, place_id = (request.GET.get("town") or "").strip(), request.GET.get("place_id")
    if town or place_id:
        from .geo import resolve_place
        hit = resolve_place(town, geoname_id=place_id)
        if not hit:
            return None, False
        for c in cities.CITIES:                     # a site city typed by hand: use the ready-made file
            if abs(c["lat"] - hit["lat"]) < 0.05 and abs(c["lon"] - hit["lon"]) < 0.05:
                return c, True
        name = hit["name"].split(",")[0].strip()
        return {"key": "town", "name": (name, _hindi_name(hit.get("id")) or name), "lat": round(hit["lat"], 3), "lon": round(hit["lon"], 3),
                "tz": hit["timezone"] or "Asia/Kolkata"}, False
    return cities.get(cities.DEFAULT), True


def _hindi_name(geoname_id):
    """The town's Devanagari name from its GeoNames aliases, if it has one."""
    import re
    if not geoname_id:
        return None
    from ..models import City
    c = City.objects.filter(geoname_id=geoname_id).only("aliases").first()
    for alias in (c.aliases or "").split("|") if c else []:
        if alias and re.fullmatch(r"[\u0900-\u097F ]+", alias):
            return alias
    return None


def slug(place):
    import re
    if place.get("key") and place["key"] != "town":
        return place["key"]
    return re.sub(r"[^a-z0-9]+", "-", place["name"][0].lower()).strip("-") or "town"


def filename(year, place, hindi, system, month_slug=None, marks=()):
    parts = ["hindu-calendar", str(year)] + ([month_slug] if month_slug else []) + [slug(place)]
    parts += (["hindi"] if hindi else []) + ([system] if system == "amanta" else []) + list(marks)
    return "-".join(parts) + ".pdf"


def site_choices(hindi):
    """[(key, label, abroad)] for the form's city list."""
    i = 1 if hindi else 0
    return [(c["key"], c["name"][i], bool(c.get("abroad"))) for c in cities.CITIES]


def ready_year(today=None):
    """The newest year with ready-made files (else the current year)."""
    from datetime import date
    years = sorted(int(y) for y in _drive())
    today = today or date.today()
    return years[-1] if years and years[-1] >= today.year else today.year


def city_links(year, key, hindi_page):
    """The four ready-made files of one city as (label, url) for the page's language first: site URLs that
    redirect to Drive, so the Drive ids stay off the pages and the host can change."""
    from django.urls import reverse
    base = reverse("hindu_calendar_year_pdf", args=[year])
    out = []
    for lang in (("hi", "en") if hindi_page else ("en", "hi")):
        for system in (default_system(key), "amanta" if default_system(key) == "purnimanta" else "purnimanta"):
            label = {("hi", "purnimanta"): ("Hindi, Purnimanta", "हिन्दी, पूर्णिमान्त"),
                     ("hi", "amanta"): ("Hindi, Amanta", "हिन्दी, अमान्त"),
                     ("en", "purnimanta"): ("English, Purnimanta", "English, पूर्णिमान्त"),
                     ("en", "amanta"): ("English, Amanta", "English, अमान्त")}[(lang, system)]
            out.append({"lang": lang, "system": system, "label": label[1 if hindi_page else 0],
                        "url": f"{base}?city={key}&lang={lang}&months={system}",
                        "ready": bool(drive_url(year, key, lang == "hi", system))})
    return out
