"""Explicit SQLite deployment settings; pure helpers also used by the migration."""
import os
import sqlite3
import re
from contextlib import closing
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured
from django.http import HttpResponse


def sqlite_path(value):
    path = Path(value)
    if not value or not path.is_absolute():
        raise ImproperlyConfigured("PANCHANG_SQLITE_PATH must be an absolute path on the persistent volume.")
    return path.resolve()


def sqlite_config(path):
    return {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": str(path),
        # IMMEDIATE avoids the SQLite read-to-write transaction upgrade race.
        # Use short transactions and do not enable ATOMIC_REQUESTS.
        "OPTIONS": {"timeout": 30, "transaction_mode": "IMMEDIATE"},
        "CONN_MAX_AGE": 0,
    }


def require_volume(path):
    """Fail closed on Railway if the configured volume is unavailable."""
    path = Path(path).resolve()
    mount = os.environ.get("RAILWAY_VOLUME_MOUNT_PATH")
    railway = bool(os.environ.get("RAILWAY_ENVIRONMENT_ID"))
    if railway and not mount:
        raise RuntimeError("Railway volume mount path is missing; refusing to use ephemeral SQLite storage.")
    if mount:
        root = Path(mount).resolve()
        mounted = os.path.ismount(root)
        # Linux bind mounts can share a device ID with their parent.
        if not mounted and Path("/proc/self/mountinfo").is_file():
            for line in Path("/proc/self/mountinfo").read_text().splitlines():
                parts = line.split()
                if len(parts) > 5:
                    name = re.sub(r"\\([0-7]{3})", lambda m: chr(int(m[1], 8)), parts[4])
                    if name == str(root):
                        mounted = True
                        break
        if not root.is_dir() or not mounted:
            raise RuntimeError("Configured Railway volume is not mounted.")
        if not path.is_relative_to(root) or path == root:
            raise RuntimeError("SQLite path must be inside the Railway volume.")
    if not path.parent.is_dir():
        raise RuntimeError("Create the database parent directory on the mounted volume first.")


def enable_wal(path):
    """At start, before serving traffic, persist WAL mode on the DB file."""
    with closing(sqlite3.connect(str(path), timeout=30)) as conn:
        mode = conn.execute("PRAGMA journal_mode=WAL").fetchone()[0]
        if mode.lower() != "wal":
            raise RuntimeError("SQLite WAL mode could not be enabled.")


def marker_path(path):
    return Path(str(path) + ".verified.json")


class CacheRouter:
    """Route only the synthetic Django cache model to the cache database."""

    @staticmethod
    def db_for_read(model, **hints):
        return "cache" if model._meta.app_label == "django_cache" else None

    db_for_write = db_for_read

    @staticmethod
    def allow_migrate(db, app_label, model_name=None, **hints):
        if db == "cache":
            return app_label == "django_cache"
        if app_label == "django_cache":
            return False
        return None


class MaintenanceMiddleware:
    """Quiesce HTTP writes and reads for an operator-controlled cutover."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.path == "/robots.txt" and request.method in ("GET", "HEAD"):
            return self.get_response(request)
        response = HttpResponse("Temporarily unavailable for maintenance.", status=503)
        response["Retry-After"] = "900"
        response["Cache-Control"] = "no-store"
        return response
