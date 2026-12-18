# core/utils/cities.py
"""
Cities that have their own daily pages: /aaj-ka-panchang/<city>/, /aaj-ka-choghadiya/<city>/, /aaj-ki-hora/<city>/.

Varanasi and Delhi are shown together on /aaj-ka-panchang/ itself, so their panchang slugs redirect there.
To add a city: append it here (key = URL slug); the sitemaps and the daily 05:30 IST build pick it up.
"""
from . import festival_calculations as fc

CITIES = [
    {"key": "varanasi", "name": ("Varanasi", "वाराणसी"), "query": "Varanasi",
     "lat": fc.VARANASI["lat"], "lon": fc.VARANASI["lon"], "tz": fc.VARANASI["tz"]},
    {"key": "delhi", "name": ("Delhi", "दिल्ली"), "query": "New Delhi", "lat": 28.6139, "lon": 77.2090, "tz": "Asia/Kolkata"},
    {"key": "mumbai", "name": ("Mumbai", "मुंबई"), "query": "Mumbai", "lat": 19.0760, "lon": 72.8777, "tz": "Asia/Kolkata"},
    {"key": "kolkata", "name": ("Kolkata", "कोलकाता"), "query": "Kolkata", "lat": 22.5726, "lon": 88.3639, "tz": "Asia/Kolkata"},
    {"key": "lucknow", "name": ("Lucknow", "लखनऊ"), "query": "Lucknow", "lat": 26.8467, "lon": 80.9462, "tz": "Asia/Kolkata"},
    {"key": "patna", "name": ("Patna", "पटना"), "query": "Patna", "lat": 25.5941, "lon": 85.1376, "tz": "Asia/Kolkata"},
    {"key": "jaipur", "name": ("Jaipur", "जयपुर"), "query": "Jaipur", "lat": 26.9124, "lon": 75.7873, "tz": "Asia/Kolkata"},
    {"key": "bhopal", "name": ("Bhopal", "भोपाल"), "query": "Bhopal", "lat": 23.2599, "lon": 77.4126, "tz": "Asia/Kolkata"},
    {"key": "ahmedabad", "name": ("Ahmedabad", "अहमदाबाद"), "query": "Ahmedabad", "lat": 23.0225, "lon": 72.5714, "tz": "Asia/Kolkata"},
    {"key": "bengaluru", "name": ("Bengaluru", "बेंगलुरु"), "query": "Bengaluru", "lat": 12.9716, "lon": 77.5946, "tz": "Asia/Kolkata"},
    {"key": "pune", "name": ("Pune", "पुणे"), "query": "Pune", "lat": 18.5204, "lon": 73.8567, "tz": "Asia/Kolkata"},
    # Cities with large Indian families abroad: the panchang is for their own sunrise and clock; festival dates on
    # these pages stay the Kashi (India) dates, and the page says so.
    {"key": "new-york", "name": ("New York", "न्यूयॉर्क"), "query": "New York", "lat": 40.7128, "lon": -74.0060,
     "tz": "America/New_York", "abroad": True},
    {"key": "london", "name": ("London", "लंदन"), "query": "London", "lat": 51.5074, "lon": -0.1278,
     "tz": "Europe/London", "abroad": True},
    {"key": "toronto", "name": ("Toronto", "टोरंटो"), "query": "Toronto", "lat": 43.6532, "lon": -79.3832,
     "tz": "America/Toronto", "abroad": True},
    {"key": "dubai", "name": ("Dubai", "दुबई"), "query": "Dubai", "lat": 25.2048, "lon": 55.2708,
     "tz": "Asia/Dubai", "abroad": True},
    {"key": "singapore", "name": ("Singapore", "सिंगापुर"), "query": "Singapore", "lat": 1.3521, "lon": 103.8198,
     "tz": "Asia/Singapore", "abroad": True},
]
BY_KEY = {c["key"]: c for c in CITIES}
DEFAULT = "varanasi"
# Shown together on /aaj-ka-panchang/; every other city has its own panchang page
ON_PANCHANG_INDEX = ("varanasi", "delhi")
PANCHANG_PAGES = [c for c in CITIES if c["key"] not in ON_PANCHANG_INDEX]


def get(key):
    return BY_KEY.get(key)


def local_today(place):
    """Today's date where the city is (a page for New York must not show India's date in New York's evening)."""
    import pytz
    from django.utils import timezone
    return timezone.now().astimezone(pytz.timezone(place["tz"])).date()
