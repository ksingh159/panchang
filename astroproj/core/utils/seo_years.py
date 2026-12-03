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
