# core/management/commands/build_calendar_pdfs.py
"""
Make the year's calendar PDFs for every site city, to upload to Google Drive (run once a year, on any computer).

    python manage.py build_calendar_pdfs --year 2027 --out calendar-pdfs/
    python manage.py build_calendar_pdfs --year 2027 --out calendar-pdfs/ --city mumbai --lang hi

Writes <out>/<year>/hindu-calendar-<year>-<city>[-hindi][-amanta].pdf: 42 cities x Hindi/English x
purnimanta/amanta = 168 files, a few seconds each. Upload the folder to Drive, share it "Anyone with the link",
and put each file's id in core/data/calendar_drive.json under the key "<city>:<hi|en>:<purnimanta|amanta>";
the download form then sends visitors straight to Drive.
"""
import logging
import time
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand

from ...pdf import calendar_pdf
from ...utils import calendar_files as cf
from ...utils import cities


class Command(BaseCommand):
    help = "Build the year's calendar PDFs for all site cities (for Google Drive)."

    def add_arguments(self, parser):
        parser.add_argument("--year", type=int, required=True)
        parser.add_argument("--out", default="calendar-pdfs")
        parser.add_argument("--city", action="append", help="only these city keys (repeatable)")
        parser.add_argument("--lang", choices=("hi", "en"), action="append")
        parser.add_argument("--months", choices=cf.SYSTEMS, action="append")
        parser.add_argument("--skip-existing", action="store_true")

    def handle(self, *args, **o):
        logging.getLogger("fontTools").setLevel(logging.ERROR)
        out = Path(o["out"]) / str(o["year"])
        out.mkdir(parents=True, exist_ok=True)
        site = getattr(settings, "SITE_URL", "") or "https://varanasipanchang.com"
        keys = o["city"] or [c["key"] for c in cities.CITIES]
        langs = o["lang"] or ["hi", "en"]
        systems = o["months"] or list(cf.SYSTEMS)
        done = 0
        for key in keys:
            place = cities.get(key)
            if not place:
                self.stderr.write(f"unknown city {key}")
                continue
            for lang in langs:
                for system in systems:
                    hindi = lang == "hi"
                    path = out / cf.filename(o["year"], place, hindi, system)
                    if o["skip_existing"] and path.exists():
                        continue
                    t = time.time()
                    path.write_bytes(calendar_pdf.render_year(o["year"], hindi, site, place, system))
                    done += 1
                    self.stdout.write(f"{path.name}  {path.stat().st_size // 1024} KB  {time.time() - t:.1f}s")
        self.stdout.write(self.style.SUCCESS(f"{done} files in {out}"))
