"""Disposable end-to-end test of the actual production migration command.

Requires all application dependencies and a new empty local PostgreSQL database.
Refuses existing tables, non-loopback URLs, or missing explicit test opt-in.
No external APIs, payment calls, real credentials or production deployment.
"""
import json
import os
import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.parse import urlsplit

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE))
os.chdir(BASE)

def run(args, env):
    return subprocess.run([sys.executable, str(BASE / "manage.py"), *args], env=env, check=True)


def main():
    parsed = urlsplit(os.environ.get("DATABASE_URL", ""))
    if (os.environ.get("TEST_CUTOVER_DISPOSABLE") != "1"
            or parsed.scheme not in ("postgres", "postgresql")
            or parsed.hostname not in ("127.0.0.1", "localhost")
            or parsed.path != "/ci_cutover"):
        raise RuntimeError("Use only a disposable local ci_cutover PostgreSQL database.")
    os.environ.update(DJANGO_SETTINGS_MODULE="astroproj.settings", PANCHANG_DB_ENGINE="postgresql",
                      PANCHANG_MAINTENANCE_MODE="true")
    import django
    django.setup()
    from django.db import connection
    if connection.vendor != "postgresql" or connection.introspection.table_names():
        raise RuntimeError("Source must be an empty disposable PostgreSQL database.")
    env = dict(os.environ)
    run(["migrate", "--noinput", "--skip-checks"], env)
    run(["createcachetable"], env)
    run(["shell", "-c", """from django.contrib.auth.models import User, Group
from django.contrib.sessions.models import Session
from core.models import UserProfile, Kundali, Purchase, Article, City, DashaPeriod
from datetime import datetime
u=User.objects.create_user(username='ci-user',password='ci-password')
g=Group.objects.create(name='ci-group')
u.groups.add(g)
UserProfile.objects.filter(user=u).update(city='Varanasi')
dt=datetime(2000,1,1,12,1,2,123456)
k=Kundali.objects.create(user=u,name='Synthetic',birth_date=dt,birth_place='Varanasi',birth_lat=25.3,birth_lon=83.0,planetary_positions={'moon':[1,2]})
DashaPeriod.objects.create(kundali=k,dasha_type='major',planet='Moon',start_date=dt,end_date=dt)
Purchase.objects.create(user=u,kundali=k,product='kundali_pdf',amount=100,gateway='dev',buyer_name='Synthetic',buyer_email='test@example.invalid')
Article.objects.create(title='Synthetic',slug='ci-article',summary='सार',body='सामग्री')
City.objects.create(geoname_id=123,name='Varanasi',ascii_name='Varanasi',search_name='varanasi',latitude=25.3,longitude=83.0,timezone='Asia/Kolkata',slug='varanasi')
Session.objects.create(session_key='ci-session',session_data='synthetic',expire_date=dt)
from django.core.cache import cache
cache.set('ci-disposable-cache','not copied')
"""], env)
    with tempfile.TemporaryDirectory() as directory:
        dest = Path(directory) / "panchang.sqlite3"
        run(["migrate_to_sqlite", "--destination", str(dest), "--confirm-writes-paused", "--skip-checks"], env)
        marker = json.loads(Path(str(dest) + ".verified.json").read_text())
        assert marker["tables"]["auth_user"] == 1
        assert marker["tables"]["core_purchase"] == 1
        # Explicit second attempt must refuse to overwrite the verified snapshot.
        bad = subprocess.run([sys.executable, str(BASE / "manage.py"), "migrate_to_sqlite",
                              "--destination", str(dest), "--confirm-writes-paused", "--skip-checks"],
                             env=env, capture_output=True, text=True)
        assert bad.returncode != 0 and "already exists" in bad.stderr
        # Actual production settings select the same data and keep cache separate.
        sqlite_env = dict(env, PANCHANG_DB_ENGINE="sqlite", PANCHANG_SQLITE_PATH=str(dest),
                          PANCHANG_MAINTENANCE_MODE="false")
        from astroproj.database import enable_wal
        enable_wal(dest)
        enable_wal(dest.with_name("panchang-cache.sqlite3"))
        run(["check"], sqlite_env)
        run(["createcachetable", "--database", "cache"], sqlite_env)
        run(["shell", "-c", """from django.contrib.auth.models import User
from django.contrib.sessions.models import Session
from django.core.cache import cache
from django.db import connection, connections
from core.models import Kundali, Purchase, Article, UserProfile, City
from datetime import datetime
assert connection.vendor=='sqlite'
u=User.objects.get(username='ci-user')
assert u.check_password('ci-password') and u.groups.filter(name='ci-group').exists()
assert UserProfile.objects.get(user=u).city=='Varanasi'
k=Kundali.objects.get(user=u)
assert k.birth_date==datetime(2000,1,1,12,1,2,123456)
assert Purchase.objects.get(user=u).kundali_id==k.pk
assert Article.objects.get(slug='ci-article').body=='सामग्री'
assert City.objects.count()==1
assert Session.objects.get(pk='ci-session').session_data=='synthetic'
assert cache.get('ci-disposable-cache') is None
cache.set('ci-new-cache',42)
assert cache.get('ci-new-cache')==42
assert 'django_cache' not in connection.introspection.table_names()
assert 'django_cache' in connections['cache'].introspection.table_names()
from django.test import Client
response=Client().get('/robots.txt',HTTP_HOST='testserver')
assert response.status_code==200, response.status_code
print('Verified real application configuration, login hash, payment relationships, cache and robots health')
"""], sqlite_env)
        run(["backup_sqlite"], sqlite_env)
        backups = list((dest.parent / "sqlite-backups").glob("*.sqlite3"))
        assert len(backups) == 1
        with sqlite3.connect(backups[0]) as backup:
            assert backup.execute("PRAGMA integrity_check").fetchone() == ("ok",)
            assert backup.execute("SELECT count(*) FROM auth_user").fetchone() == (1,)
        # Verify the original source and all its durable records remain available.
        run(["shell", "-c", "from django.contrib.auth.models import User; from core.models import Purchase; assert User.objects.count()==1 and Purchase.objects.count()==1"], env)
        print("PASS: real PostgreSQL-to-SQLite management command, opt-in configuration, no-overwrite safeguard, source preservation and backup")


if __name__ == "__main__":
    main()
