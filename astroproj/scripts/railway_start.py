"""Railway entry point: PostgreSQL release at predeploy, SQLite release on mounted volume."""
import json
import os
import signal
import sqlite3
import subprocess
import sys
import threading
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE))
os.chdir(BASE)
MANAGE = [sys.executable, str(BASE / "manage.py")]
GUNICORN = [sys.executable, "-m", "gunicorn", "astroproj.wsgi", "--workers", "1",
            "--threads", "6", "--worker-class", "gthread", "--timeout", "120",
            "--max-requests", "300", "--max-requests-jitter", "50"]


def enabled(name):
    return os.environ.get(name, "").lower() in ("true", "1", "yes")


def daily_loop(db, stop):
    """The existing external cron service cannot access the web service volume."""
    completed = db.parent / ".panchang-daily-completed"
    while not stop.is_set():
        now = datetime.now(ZoneInfo("Asia/Kolkata"))
        day = now.date().isoformat()
        previous = completed.read_text().strip() if completed.exists() else ""
        if (now.hour, now.minute) >= (5, 30) and previous != day:
            # Backup first, then the existing daily Panchang/push/housekeeping job.
            for args in (["backup_sqlite"], ["daily"]):
                if stop.is_set():
                    return
                process = subprocess.Popen(MANAGE + args)
                while process.poll() is None:
                    if stop.wait(5):
                        process.terminate()
                        try:
                            process.wait(timeout=10)
                        except subprocess.TimeoutExpired:
                            process.kill()
                            process.wait()
                        return
                if process.returncode:
                    print("SQLite daily job failed; retrying in 10 minutes.", flush=True)
                    break
            else:
                tmp = completed.with_suffix(".tmp")
                tmp.write_text(day + "\n")
                os.replace(tmp, completed)
        stop.wait(600 if previous != day else 60)


def main():
    sqlite_mode = os.environ.get("PANCHANG_DB_ENGINE", "auto").lower() == "sqlite"
    if not sqlite_mode and os.environ.get("RAILWAY_ENVIRONMENT_ID") and not os.environ.get("DATABASE_URL"):
        raise RuntimeError("No DATABASE_URL on Railway; refusing accidental ephemeral database.")
    if "--predeploy" in sys.argv:
        if sqlite_mode:
            print("SQLite release deferred until Railway mounts the application volume.")
        else:
            subprocess.run(MANAGE + ["release"], check=True)
        return
    if not sqlite_mode:
        os.execv(sys.executable, GUNICORN)
    from astroproj.database import enable_wal, marker_path, require_volume, sqlite_path
    db = sqlite_path(os.environ.get("PANCHANG_SQLITE_PATH", ""))
    require_volume(db)
    if not db.is_file() or not marker_path(db).is_file():
        raise RuntimeError("Verified database and migration marker are required; refusing an empty production database.")
    report = json.loads(marker_path(db).read_text())
    if report.get("format") != 1 or report.get("database") != db.name or not report.get("tables"):
        raise RuntimeError("SQLite verification marker is invalid.")
    with sqlite3.connect(db.as_uri() + "?mode=ro", uri=True) as conn:
        if conn.execute("PRAGMA quick_check").fetchone() != ("ok",):
            raise RuntimeError("SQLite database failed quick_check.")
    enable_wal(db)
    # The cache is disposable; this database is created only after the volume is mounted.
    cache = db.with_name("panchang-cache.sqlite3")
    if db == cache:
        raise RuntimeError("The main database cannot use the reserved cache filename.")
    enable_wal(cache)
    os.chmod(cache, 0o600)
    subprocess.run(MANAGE + ["backup_sqlite"], check=True)
    subprocess.run(MANAGE + ["release"], check=True)
    stop = threading.Event()
    process = subprocess.Popen(GUNICORN)
    def shutdown(signum, frame):
        stop.set()
        if process.poll() is None:
            process.send_signal(signum)
    signal.signal(signal.SIGTERM, shutdown)
    signal.signal(signal.SIGINT, shutdown)
    job = None
    if not enabled("PANCHANG_MAINTENANCE_MODE") and not enabled("PANCHANG_DISABLE_SQLITE_DAILY"):
        job = threading.Thread(target=daily_loop, args=(db, stop), daemon=True)
        job.start()
    try:
        return process.wait()
    finally:
        stop.set()
        if job:
            job.join(timeout=20)


if __name__ == "__main__":
    sys.exit(main())
