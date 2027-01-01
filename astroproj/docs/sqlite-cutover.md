# Production SQLite cutover (explicit opt-in)

The branch does not switch the live database merely by being deployed. Keep the
existing DATABASE_URL and PostgreSQL volume. Default auto mode uses PostgreSQL
as before. Only explicit PANCHANG_DB_ENGINE=sqlite selects SQLite. PostgreSQL
remains supported. Do not delete any database as part of deployment.

## Before cutover

1. Review/merge this branch and deploy it while the application still uses PostgreSQL.
   Confirm normal site functionality. Baseline Railway memory/CPU and HTTP latency
   for representative date, festival, city and Kundali pages.
2. Make a verified Railway PostgreSQL backup and independent export; ensure it
   includes user, payment, authentication, session and application data. Keep a
   recovery copy outside the web-service volume. Verify sufficient free disk space
   for the SQLite database, cache, temporary copy and seven local backups.
3. Schedule a maintenance window. Disable the separate Railway daily cron service
   and any other write-producing jobs; stop new payments, drain/reconcile outstanding
   payment callbacks, and set PANCHANG_MAINTENANCE_MODE=true on the web service.
   Redeploy, verify public pages return 503 and /robots.txt remains healthy, and
   ensure no previous app deployment/workers are writing. The operator is responsible
   for fully quiescing external writers; do not run a live writable-source migration.

## Create and verify the copy (in the web service console, still on PostgreSQL)

    cd /app
    source .venv/bin/activate
    printf '%s\n' "$RAILWAY_VOLUME_MOUNT_PATH"
    mkdir -p "$RAILWAY_VOLUME_MOUNT_PATH/database"
    chmod 700 "$RAILWAY_VOLUME_MOUNT_PATH/database"
    python manage.py migrate_to_sqlite --destination "$RAILWAY_VOLUME_MOUNT_PATH/database/panchang.sqlite3" --confirm-writes-paused

First confirm that the printed mount path is the actual existing application volume
and is nonempty; do not proceed if the volume is absent. Use a new destination
filename if repeating a failed migration. The command refuses to overwrite an
existing database. It uses a repeatable-read, read-only PostgreSQL snapshot, creates
the target schema in a separate process, copies every managed model and auto-created
many-to-many table with explicit IDs, and preserves timestamps/password hashes.
It validates all rows with per-table fingerprints, counts, referential integrity
and SQLite integrity checks. Unknown or missing tables cause failure rather than
silent data loss. Cache entries and Django migration bookkeeping are regenerated,
not copied. Cache may be cold temporarily. No user data is logged; only counts.
Do not publish/enable the target if the command fails.

## Switch while maintenance is still enabled

Set the following on the web service in Railway (use the actual literal mounted
path rather than a shell expression in the variable value):

- PANCHANG_DB_ENGINE=sqlite
- PANCHANG_SQLITE_PATH=/actual-volume/database/panchang.sqlite3
- PANCHANG_MAINTENANCE_MODE=true

Leave DATABASE_URL present for rollback. The SQLite startup script requires the
verified database and marker, enables WAL for both the main DB and a separate
cache DB, makes a checked backup, runs release and starts the existing Gunicorn
configuration. It does not attempt database work in the predeploy step, when the
volume is unavailable. Allow startup time for cold cache warming.

In the new console, confirm:

    python manage.py shell -c "from django.db import connection; from django.contrib.auth import get_user_model; from core.models import Purchase, City, PanchangEvent, FestivalDate; print(connection.vendor, [(m.__name__,m.objects.count()) for m in (get_user_model(),Purchase,City,PanchangEvent,FestivalDate)])"
    python manage.py check
    python manage.py backup_sqlite

Compare to the migration report. Check login and test passwords using existing
test accounts in a staging deployment or controlled smoke test; validate private
PDF access, OAuth, payments, city search, Panchang, festival, Yoga, Grahan and
Hindi/English articles. Verify the database remains intact after a redeploy.
Do not send a live payment for testing; use test/sandbox gateway where available.
Run representative concurrent application requests and measure P95 latency,
SQLite lock errors, cache latency, worker RSS, and total Railway service memory.
Then remove PANCHANG_MAINTENANCE_MODE and redeploy; verify live website and
monitor errors/payment callbacks. Keep the PostgreSQL service until validation
and comparison are complete.

## Daily jobs and backups

SQLite uses the mounted web service, not the old separate Railway cron service.
The web startup process schedules the existing daily management command at or
after 05:30 IST, with a persistent completion marker and a checked backup first.
Disable old cron and ensure only one web replica is running. If needed, disable
the new scheduler with PANCHANG_DISABLE_SQLITE_DAILY=true and run the existing
daily command manually *on the volume-mounted web service*. It doesn't run
during maintenance. Failures retry; notification code already suppresses recent
duplicate sends, but review external callback/retry behavior.

The main data and regenerable cache use separate SQLite files with WAL, a 30s
busy timeout and IMMEDIATE transactions. This isolates cache writer locks from
user and payment writes. Do not enable global ATOMIC_REQUESTS. Benchmark actual
cache load: SQLite still allows just one writer per database at a time.

Backups are consistent online SQLite snapshots, not a raw copy of the live WAL
database. The last seven private snapshots are retained on the volume by default;
PANCHANG_SQLITE_BACKUP_KEEP=0 disables local rotation. Export verified backups
regularly to a separate secure location; same-volume backups cannot protect
against loss of that volume. Monitor disk space and test restores. The cache
database is disposable and not part of the data backup.

## Rollback

Before admitting new SQLite writes, rollback is simply changing
PANCHANG_DB_ENGINE=postgresql (and keeping DATABASE_URL), redeploying in
maintenance, verifying the original PostgreSQL database, and resuming the old
daily cron only after traffic is safely restored. Once SQLite accepts writes,
PostgreSQL is stale: do **not** blindly switch back. Freeze writes and reconcile
or migrate new records back to a fresh PostgreSQL database with tested tooling.
The existing PostgreSQL schema support is retained, not a claim that a reverse
migration has already been implemented or tested.

## Tests

Run from astroproj/: `python scripts/test_sqlite_transfer.py` (uses synthetic data,
temporary SQLite files and real ORM models). Optional PostgreSQL source test:
set TEST_TRANSFER_POSTGRES_URL to a **new empty disposable** PostgreSQL database
and TEST_TRANSFER_ALLOW_DISPOSABLE_DB=1; never set this to production.
Full application tests and real Railway validation are still required.
