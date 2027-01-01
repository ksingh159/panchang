"""One-way snapshot copy; does not alter PostgreSQL or activate SQLite."""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import connections, transaction
from django.db.migrations.executor import MigrationExecutor

from astroproj.database import marker_path, require_volume, sqlite_config, sqlite_path
from astroproj.sqlite_transfer import copy_models


class Command(BaseCommand):
    help = "Copy a quiesced PostgreSQL database to a new SQLite file on the application volume."

    def add_arguments(self, parser):
        parser.add_argument("--destination", required=True)
        parser.add_argument("--confirm-writes-paused", action="store_true")

    def handle(self, *args, **options):
        if not options["confirm_writes_paused"]:
            raise CommandError("Stop web writes, payment callbacks and all background jobs first; then confirm.")
        source = connections["default"]
        if source.vendor != "postgresql":
            raise CommandError("Run while the default database is PostgreSQL, not after cutover.")
        if not os.environ.get("PANCHANG_MAINTENANCE_MODE", "").lower() in ("true", "1", "yes"):
            raise CommandError("Enable PANCHANG_MAINTENANCE_MODE on the web service before copying.")
        destination = sqlite_path(options["destination"])
        if destination.name == "panchang-cache.sqlite3":
            raise CommandError("Destination cannot be the reserved cache database name.")
        require_volume(destination)
        if destination.exists() or marker_path(destination).exists():
            raise CommandError("Destination or verification marker already exists; use a new path.")
        fd, temporary = tempfile.mkstemp(prefix=".sqlite-migration-", suffix=".sqlite3", dir=destination.parent)
        os.close(fd)
        temp = Path(temporary)
        target_alias = "migration_target"
        published = False
        try:
            # Migrate in a separate process where the target is default. This
            # also protects the source from historical data migrations that
            # do not explicitly select a Django database alias.
            env = dict(os.environ, PANCHANG_DB_ENGINE="sqlite", PANCHANG_SQLITE_PATH=str(temp))
            subprocess.run([sys.executable, str(settings.BASE_DIR / "manage.py"),
                            "migrate", "--noinput", "--skip-checks"], env=env, check=True)
            target_config = dict(source.settings_dict)
            target_config.update(sqlite_config(temp))
            target_config.update(USER="", PASSWORD="", HOST="", PORT="", TIME_ZONE=None)
            connections.databases[target_alias] = target_config
            target = connections[target_alias]
            cached = {"django_cache"}
            cache_conf = settings.CACHES.get("default", {})
            if cache_conf.get("BACKEND", "").endswith("DatabaseCache"):
                cached.add(cache_conf["LOCATION"])
            with transaction.atomic(using="default"):
                with source.cursor() as cursor:
                    cursor.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
                executor = MigrationExecutor(source)
                if executor.migration_plan(executor.loader.graph.leaf_nodes()):
                    raise CommandError("Source database has unapplied migrations. Deploy the schema first.")
                counts = copy_models("default", target_alias, cached, self.stdout.write)
            target.close()
            # Hard-link publication is atomic and does not overwrite an existing file.
            os.link(temp, destination)
            published = True
            marker = {"format": 1, "database": destination.name, "tables": counts}
            with marker_path(destination).open("x", encoding="utf-8") as f:
                json.dump(marker, f, indent=2, sort_keys=True)
            os.chmod(marker_path(destination), 0o600)
            self.stdout.write(self.style.SUCCESS(
                f"Verified SQLite copy: {len(counts)} tables, {sum(counts.values())} rows. "
                "PostgreSQL remains unchanged. Keep writes paused until cutover."))
        except Exception as exc:
            if published:
                self.stderr.write("SQLite file exists but cutover is not approved unless the verification marker is complete.")
            raise CommandError(f"Migration did not complete: {exc}") from exc
        finally:
            if target_alias in connections.databases:
                connections[target_alias].close()
            for path in (temp, Path(str(temp) + "-wal"), Path(str(temp) + "-shm"), Path(str(temp) + "-journal")):
                path.unlink(missing_ok=True)
