"""
The one rule for which city a page is worked out for (owner's rule, 30 Nov 2026):

  1. a city picked on this request (?place_id or ?city from a location box), which is also remembered;
  2. the signed-in user's saved city (their profile);
  3. the city this visitor last chose (kept in the session, i.e. the session cookie);
  4. Varanasi.

Every page that shows times for a place gets (lat, lon, tz, name) from ``current()``, so the heading text
("times for X") and the location box always show the same city.
"""
from . import cities as cl
from .geo import resolve_place

DEFAULT_KEY = cl.DEFAULT          # "varanasi"


def default_place():
    v = cl.get(DEFAULT_KEY)
    return v["lat"], v["lon"], v["tz"], v["name"][0]


def remember(request, lat, lon, tz, name):
    """Keep the visitor's choice for their next pages (signed in or not; for a signed-in user the profile still
    comes first, and the profile itself is changed only on the profile page)."""
    request.session.update({"lat": lat, "lon": lon, "timezone": tz, "city": name})


def saved(request):
    """(lat, lon, tz, name) the user has saved (profile) or last chose (session), or None."""
    if getattr(request, "user", None) is not None and request.user.is_authenticated:
        p = getattr(request.user, "profile", None)
        if p and p.city and p.latitude is not None and p.longitude is not None:
            return p.latitude, p.longitude, p.timezone or "Asia/Kolkata", p.city
    s = getattr(request, "session", None)
    if s is not None and s.get("city") and s.get("lat") is not None and s.get("lon") is not None:
        return s["lat"], s["lon"], s.get("timezone") or "Asia/Kolkata", s["city"]
    return None


def picked(request):
    """The city picked on this request (?place_id / ?city), remembered for later pages; None if none or unknown."""
    place_id, text = request.GET.get("place_id"), request.GET.get("city", "").strip()
    if not (place_id or text):
        return None
    hit = resolve_place(text, geoname_id=place_id)
    if hit:
        place = (hit["lat"], hit["lon"], hit["timezone"], hit["name"])
    else:
        c = _site_city(text)               # the site's own city list, also when the GeoNames table is empty
        if not c:
            return None
        place = (c["lat"], c["lon"], c["tz"], c["name"][0])
    remember(request, *place)
    return place


def _site_city(text):
    key = (text or "").split(",")[0].strip().lower()
    for c in cl.CITIES:
        if key and key in (c["key"], c["query"].lower(), c["name"][0].lower(), c["name"][1]):
            return c
    return None


def current(request):
    """(lat, lon, tz, name): picked on this request, else saved, else Varanasi."""
    return picked(request) or saved(request) or default_place()


def is_default(place):
    """True when the place is the Varanasi default (by name or within ~1 km of it)."""
    lat, lon, _, name = place
    v = cl.get(DEFAULT_KEY)
    return name.strip().lower() in ("varanasi", "वाराणसी", "banaras", "kashi") or (
        abs(lat - v["lat"]) < 0.01 and abs(lon - v["lon"]) < 0.01)
