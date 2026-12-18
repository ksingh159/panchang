# core/utils/cities.py
"""
Cities that have their own daily pages: /aaj-ka-panchang/<city>/, /aaj-ka-choghadiya/<city>/, /aaj-ki-hora/<city>/.

Varanasi is /aaj-ka-panchang/ itself, so its panchang slug redirects there; Delhi and the rest have their own pages.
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
    # Tier 2 and 3 cities (Hindi belt and the big pilgrim towns)
    {"key": "prayagraj", "name": ("Prayagraj", "प्रयागराज"), "query": "Prayagraj", "lat": 25.4358, "lon": 81.8463, "tz": "Asia/Kolkata"},
    {"key": "ayodhya", "name": ("Ayodhya", "अयोध्या"), "query": "Ayodhya", "lat": 26.7922, "lon": 82.1998, "tz": "Asia/Kolkata"},
    {"key": "gorakhpur", "name": ("Gorakhpur", "गोरखपुर"), "query": "Gorakhpur", "lat": 26.7606, "lon": 83.3732, "tz": "Asia/Kolkata"},
    {"key": "kanpur", "name": ("Kanpur", "कानपुर"), "query": "Kanpur", "lat": 26.4499, "lon": 80.3319, "tz": "Asia/Kolkata"},
    {"key": "agra", "name": ("Agra", "आगरा"), "query": "Agra", "lat": 27.1767, "lon": 78.0081, "tz": "Asia/Kolkata"},
    {"key": "mathura", "name": ("Mathura", "मथुरा"), "query": "Mathura", "lat": 27.4924, "lon": 77.6737, "tz": "Asia/Kolkata"},
    {"key": "meerut", "name": ("Meerut", "मेरठ"), "query": "Meerut", "lat": 28.9845, "lon": 77.7064, "tz": "Asia/Kolkata"},
    {"key": "bareilly", "name": ("Bareilly", "बरेली"), "query": "Bareilly", "lat": 28.367, "lon": 79.4304, "tz": "Asia/Kolkata"},
    {"key": "haridwar", "name": ("Haridwar", "हरिद्वार"), "query": "Haridwar", "lat": 29.9457, "lon": 78.1642, "tz": "Asia/Kolkata"},
    {"key": "dehradun", "name": ("Dehradun", "देहरादून"), "query": "Dehradun", "lat": 30.3165, "lon": 78.0322, "tz": "Asia/Kolkata"},
    {"key": "indore", "name": ("Indore", "इंदौर"), "query": "Indore", "lat": 22.7196, "lon": 75.8577, "tz": "Asia/Kolkata"},
    {"key": "ujjain", "name": ("Ujjain", "उज्जैन"), "query": "Ujjain", "lat": 23.1765, "lon": 75.7885, "tz": "Asia/Kolkata"},
    {"key": "gwalior", "name": ("Gwalior", "ग्वालियर"), "query": "Gwalior", "lat": 26.2183, "lon": 78.1828, "tz": "Asia/Kolkata"},
    {"key": "jabalpur", "name": ("Jabalpur", "जबलपुर"), "query": "Jabalpur", "lat": 23.1815, "lon": 79.9864, "tz": "Asia/Kolkata"},
    {"key": "raipur", "name": ("Raipur", "रायपुर"), "query": "Raipur", "lat": 21.2514, "lon": 81.6296, "tz": "Asia/Kolkata"},
    {"key": "ranchi", "name": ("Ranchi", "रांची"), "query": "Ranchi", "lat": 23.3441, "lon": 85.3096, "tz": "Asia/Kolkata"},
    {"key": "gaya", "name": ("Gaya", "गया"), "query": "Gaya", "lat": 24.7914, "lon": 85.0002, "tz": "Asia/Kolkata"},
    {"key": "muzaffarpur", "name": ("Muzaffarpur", "मुज़फ़्फ़रपुर"), "query": "Muzaffarpur", "lat": 26.1209, "lon": 85.3647, "tz": "Asia/Kolkata"},
    {"key": "darbhanga", "name": ("Darbhanga", "दरभंगा"), "query": "Darbhanga", "lat": 26.1542, "lon": 85.8918, "tz": "Asia/Kolkata"},
    {"key": "jodhpur", "name": ("Jodhpur", "जोधपुर"), "query": "Jodhpur", "lat": 26.2389, "lon": 73.0243, "tz": "Asia/Kolkata"},
    {"key": "udaipur", "name": ("Udaipur", "उदयपुर"), "query": "Udaipur", "lat": 24.5854, "lon": 73.7125, "tz": "Asia/Kolkata"},
    {"key": "nagpur", "name": ("Nagpur", "नागपुर"), "query": "Nagpur", "lat": 21.1458, "lon": 79.0882, "tz": "Asia/Kolkata"},
    {"key": "nashik", "name": ("Nashik", "नासिक"), "query": "Nashik", "lat": 19.9975, "lon": 73.7898, "tz": "Asia/Kolkata"},
    {"key": "surat", "name": ("Surat", "सूरत"), "query": "Surat", "lat": 21.1702, "lon": 72.8311, "tz": "Asia/Kolkata"},
    {"key": "chandigarh", "name": ("Chandigarh", "चंडीगढ़"), "query": "Chandigarh", "lat": 30.7333, "lon": 76.7794, "tz": "Asia/Kolkata"},
    {"key": "amritsar", "name": ("Amritsar", "अमृतसर"), "query": "Amritsar", "lat": 31.634, "lon": 74.8723, "tz": "Asia/Kolkata"},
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
ON_PANCHANG_INDEX = ("varanasi",)          # Delhi has its own page, like every other city
PANCHANG_PAGES = [c for c in CITIES if c["key"] not in ON_PANCHANG_INDEX]


def get(key):
    return BY_KEY.get(key)


def local_today(place):
    """Today's date where the city is (a page for New York must not show India's date in New York's evening)."""
    import pytz
    from django.utils import timezone
    return timezone.now().astimezone(pytz.timezone(place["tz"])).date()
