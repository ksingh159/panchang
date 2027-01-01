"""Standalone database-only regression test using two temporary SQLite databases.

Run from astroproj/ with Django/allauth installed. No production settings/data.
"""
import os
import sys
import tempfile
from datetime import datetime
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE))

from django.apps import AppConfig
from django.conf import settings
from astroproj.database import sqlite_config, CacheRouter, enable_wal


class DatabaseOnlyCore(AppConfig):
    name = "core"
    default_auto_field = "django.db.models.BigAutoField"
    # This test exercises the real models and migrations, not the astrology views.


def main(root):
    databases = {name: sqlite_config(root / filename) for name, filename in
                 (("default", "source.sqlite3"), ("target", "target.sqlite3"), ("cache", "cache.sqlite3"))}
    pg_url = os.environ.get("TEST_TRANSFER_POSTGRES_URL")
    if pg_url:
        if os.environ.get("TEST_TRANSFER_ALLOW_DISPOSABLE_DB") != "1":
            raise RuntimeError("Use only a new disposable PostgreSQL database, never production.")
        import dj_database_url
        databases["default"] = dj_database_url.parse(pg_url)
    settings.configure(
        SECRET_KEY="test-only-not-production", USE_TZ=False, TIME_ZONE="Asia/Kolkata",
        INSTALLED_APPS=["django.contrib.auth", "django.contrib.contenttypes",
                        "django.contrib.sessions", "django.contrib.admin", "django.contrib.sites",
                        "allauth", "allauth.account", "allauth.socialaccount",
                        "__main__.DatabaseOnlyCore"],
        MIDDLEWARE=["allauth.account.middleware.AccountMiddleware"],
        SITE_ID=1, DEFAULT_AUTO_FIELD="django.db.models.BigAutoField",
        DATABASES=databases,
        DATABASE_ROUTERS=["astroproj.database.CacheRouter"],
        CACHES={"default": {"BACKEND": "django.core.cache.backends.db.DatabaseCache",
                            "LOCATION": "django_cache"}},
        PANCHANG_DB_ENGINE="sqlite", BASE_DIR=BASE,
    )
    import django
    django.setup()
    from django.contrib.auth.models import Group, User
    from django.contrib.sessions.models import Session
    from django.core.cache import cache
    from django.core.management import call_command
    from django.db import connections
    from core.models import City, Kundali, DashaPeriod, Purchase, Article, UserProfile
    from astroproj.sqlite_transfer import copy_models

    if pg_url and connections["default"].introspection.table_names():
        raise RuntimeError("PostgreSQL test database must be empty.")
    for alias in ("default", "target"):
        call_command("migrate", database=alias, interactive=False, verbosity=0, skip_checks=True)
        if not (pg_url and alias == "default"):
            enable_wal(root / (("source" if alias == "default" else alias) + ".sqlite3"))
    call_command("createcachetable", database="cache", verbosity=0)
    enable_wal(root / "cache.sqlite3")
    assert CacheRouter.db_for_write(cache.cache_model_class) == "cache"
    assert "django_cache" not in connections["default"].introspection.table_names()
    assert "django_cache" in connections["cache"].introspection.table_names()

    u = User.objects.create_user(username="synthetic-user", password="synthetic-password")
    g = Group.objects.create(name="synthetic-group")
    u.groups.add(g)
    UserProfile.objects.filter(user=u).update(city="Varanasi")
    dt = datetime(2000, 1, 1, 12, 1, 2, 123456)
    k = Kundali.objects.create(user=u, name="Synthetic", birth_date=dt, birth_place="Varanasi",
                              birth_lat=25.3, birth_lon=83.0, planetary_positions={"moon": [1, 2]})
    DashaPeriod.objects.create(kundali=k, dasha_type="major", planet="Moon", start_date=dt, end_date=dt)
    order = Purchase.objects.create(user=u, kundali=k, product="kundali_pdf", amount=100,
                                    gateway="dev", buyer_name="Synthetic", buyer_email="test@example.invalid")
    Article.objects.create(title="Synthetic", slug="synthetic", summary="सार", body="सामग्री")
    City.objects.create(geoname_id=123, name="Varanasi", ascii_name="Varanasi", search_name="varanasi",
                        latitude=25.3, longitude=83.0, timezone="Asia/Kolkata", slug="varanasi")
    Session.objects.create(session_key="synthetic-session", session_data="synthetic", expire_date=dt)
    if pg_url:
        from django.db import transaction
        with transaction.atomic():
            with connections["default"].cursor() as cursor:
                cursor.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
            counts = copy_models("default", "target")
    else:
        counts = copy_models("default", "target")
    restored = User.objects.using("target").get(pk=u.pk)
    assert restored.check_password("synthetic-password") and restored.password == u.password
    assert restored.groups.using("target").filter(pk=g.pk).exists()
    assert Kundali.objects.using("target").get(pk=k.pk).birth_date == dt
    assert Purchase.objects.using("target").get(pk=order.pk).token == order.token
    assert Article.objects.using("target").get(slug="synthetic").body == "सामग्री"
    assert Session.objects.using("target").get(pk="synthetic-session").session_data == "synthetic"
    assert User.objects.using("target").bulk_create([User(username="next-user")])[0].pk > u.pk

    from django.db.models import F
    def task(i):
        cache.set(f"test-{i}", i)
        assert cache.get(f"test-{i}") == i
        assert City.objects.count() == 1
        Purchase.objects.filter(pk=order.pk).update(download_count=F("download_count") + 1)
        connections.close_all()
    with ThreadPoolExecutor(max_workers=6) as pool:
        list(pool.map(task, range(120)))
    assert Purchase.objects.get(pk=order.pk).download_count == 120
    # Test verified online backup (settings default is the source file).
    if not pg_url:
        call_command("backup_sqlite")
        import sqlite3
        backups = list((root / "sqlite-backups").glob("*.sqlite3"))
        assert len(backups) == 1
        with sqlite3.connect(backups[0]) as backup:
            assert backup.execute("PRAGMA integrity_check").fetchone() == ("ok",)
            assert backup.execute("SELECT COUNT(*) FROM auth_user").fetchone() == (1,)
    connections.close_all()
    print(f"PASS: {'PostgreSQL' if pg_url else 'SQLite'} to SQLite; {len(counts)} real model tables, preserved credentials, relations, timestamps, Hindi, "
          "sessions, IDs and 120 concurrent cache operations and atomic order counter updates." + (" Verified online backup." if not pg_url else ""))


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as directory:
        main(Path(directory))
