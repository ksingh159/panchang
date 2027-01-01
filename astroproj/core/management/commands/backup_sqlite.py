"""Consistent private SQLite online backups, including committed WAL data."""
import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from astroproj.database import require_volume


class Command(BaseCommand):
    help = "Create a checked SQLite snapshot alongside the live database on the volume."

    def handle(self, *args, **options):
        if settings.PANCHANG_DB_ENGINE != "sqlite":
            raise CommandError("SQLite backups require explicit SQLite mode.")
        source = Path(settings.DATABASES["default"]["NAME"])
        require_volume(source)
        if not source.is_file():
            raise CommandError("Source SQLite database is missing.")
        folder = source.parent / "sqlite-backups"
        folder.mkdir(mode=0o700, exist_ok=True)
        if folder.is_symlink() or not folder.is_dir():
            raise CommandError("Backup directory must be a real directory.")
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
        destination = folder / f"panchang-{stamp}.sqlite3"
        temp = destination.with_suffix(".tmp")
        fd = os.open(temp, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        os.close(fd)
        try:
            with sqlite3.connect(source.as_uri() + "?mode=ro", uri=True, timeout=30) as src:
                with sqlite3.connect(temp, timeout=30) as dst:
                    src.backup(dst, pages=256, sleep=0.05)
                    if dst.execute("PRAGMA integrity_check").fetchone() != ("ok",):
                        raise CommandError("Backup integrity check failed.")
                    if dst.execute("PRAGMA foreign_key_check").fetchone():
                        raise CommandError("Backup foreign-key check failed.")
            os.replace(temp, destination)
            self.stdout.write(self.style.SUCCESS(f"Verified SQLite snapshot: {destination.name}"))
            # Retain seven verified local snapshots by default. Set 0 to keep all.
            keep = int(os.environ.get("PANCHANG_SQLITE_BACKUP_KEEP", "7"))
            if keep > 0:
                snapshots = sorted(folder.glob("panchang-*.sqlite3"), reverse=True)
                for old in snapshots[keep:]:
                    old.unlink()
        finally:
            temp.unlink(missing_ok=True)
