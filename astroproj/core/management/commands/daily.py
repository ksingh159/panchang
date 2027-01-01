"""Daily jobs, for one Railway cron job at "0 0 * * *" (= 05:30 IST): python manage.py daily

It first builds today's /aaj-ka-panchang/ page, so the page's "Updated 05:30 IST" is when it was really computed,
then does the housekeeping.

Expired order PDFs are not purged here: they live on the web service's volume, which a cron service cannot see.
The web service purges them itself once a day (core/utils/pdf_store.py, DailyHousekeepingMiddleware).
"""
import os

from django.conf import settings
from django.core.management import call_command
from django.core.management.base import BaseCommand


def purge_expired_cache():
    """Delete expired rows from the database cache table; returns how many (0 when the cache is not DatabaseCache).

    Django removes expired rows only while culling inside a request, which settings.py now keeps from happening."""
    conf = settings.CACHES.get("default", {})
    if not conf.get("BACKEND", "").endswith("DatabaseCache"):
        return 0
    from django.core.cache import cache
    from django.db import connections, router
    from django.utils import timezone
    conn = connections[router.db_for_write(cache.cache_model_class)]
    table = conn.ops.quote_name(conf["LOCATION"])
    now = timezone.now().replace(microsecond=0)      # compared exactly as DatabaseCache._cull does
    with conn.cursor() as cursor:
        cursor.execute(f"DELETE FROM {table} WHERE expires < %s", [conn.ops.adapt_datetimefield_value(now)])
        return cursor.rowcount


class Command(BaseCommand):
    help = "Build today's Aaj Ka Panchang (all cities, choghadiya, hora), delete expired sessions and unclaimed guest kundalis, refill the grahan cache."

    def handle(self, *args, **options):
        if os.environ.get("PANCHANG_MAINTENANCE_MODE", "").lower() in ("true", "1", "yes"):
            self.stdout.write("Daily job paused for maintenance.")
            return
        if getattr(settings, "PANCHANG_DB_ENGINE", "auto") == "sqlite":
            from astroproj.database import require_volume
            require_volume(settings.DATABASES["default"]["NAME"])
        from core.utils import aaj_panchang
        snap = aaj_panchang.build_all()
        self.stdout.write(f"Aaj Ka Panchang for {snap['date']} built at {snap['computed_at']:%H:%M} IST")
        from core.utils import indexnow
        self.stdout.write(f"IndexNow: {indexnow.ping_today()}")
        try:                                   # after the build, so the message reads today's stored panchang
            from core.utils import webpush
            self.stdout.write(f"Morning notification: {webpush.send_morning()}")
        except Exception as e:                 # never stop the housekeeping below
            self.stderr.write(f"Morning notification failed: {e}")
        call_command("clearsessions")
        try:
            self.stdout.write(f"Expired cache rows deleted: {purge_expired_cache()}")
        except Exception as e:                 # never stop the housekeeping below
            self.stderr.write(f"Cache purge failed: {e}")
        from core.view_kundali import purge_guest_kundalis
        self.stdout.write(f"Guest kundalis older than 30 days deleted: {purge_guest_kundalis()}")
        # Cached globe data lasts 90 days and the cache can cull entries, and the year window moves every
        # 1 January; refilling nightly means a visitor never pays for the calculation.
        call_command("precompute_grahan")
        self.stdout.write(self.style.SUCCESS("Daily housekeeping done."))

