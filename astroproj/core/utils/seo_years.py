"""Which years of the year-based pages (festivals, muhurat, yogas, vrat) Google should index.

The pages work for any year from 1900 to 2200, and each linked to the year before and after, so a crawler could
walk the whole range: Search Console (Dec 2026) showed festival pages from 2012 to 2090, the past ones taking more
than half the impressions at a 0.15% click rate. They also make the site look like thousands of near-identical
template pages, which is what AdSense rejects as "low value content".

Pages outside the window still work for visitors but say "noindex, follow", and links leading out of the window
carry rel="nofollow".
"""
from datetime import datetime

import pytz

YEARS_BACK = 2     # last year and the year before stay indexed (people still look up recent dates)
YEARS_AHEAD = 10   # wedding / upanayan muhurat searches reach about a decade ahead


# Day pages (/panchang/date/<day>/) work for every day from 1900 to 2200. Only the coming weeks are worth a search
# result; the rest stay reachable for visitors but say "noindex, follow" (AdSense "low value content", 20 Dec 2026).
DAYS_BACK = 7
DAYS_AHEAD = 60

# /aaj-ka-choghadiya/<city>/ and /aaj-ki-hora/<city>/ repeat one table per city. Until AdSense approves the site only
# the plain pages (Varanasi) are indexed; set True to put the city pages back in the sitemap and the index.
INDEX_CITY_PERIODS = False


def indexable_day(d, today=None):
    """True when the panchang page for date d should be indexed."""
    from datetime import date, timedelta
    t = today or datetime.now(pytz.timezone("Asia/Kolkata")).date()
    return isinstance(d, date) and t - timedelta(days=DAYS_BACK) <= d <= t + timedelta(days=DAYS_AHEAD)


def this_year():
    return datetime.now(pytz.timezone("Asia/Kolkata")).year


def indexable(year, today_year=None):
    """True when /<...>/<year>/ pages should be indexed."""
    try:
        y = int(year)
    except (TypeError, ValueError):
        return False
    t = today_year or this_year()
    return t - YEARS_BACK <= y <= t + YEARS_AHEAD
