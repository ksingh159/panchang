"""
Build the sample reports (PDF and the answer text as JSON) for the engine-upgrade before/after comparison.

    python scripts/sample_reports.py --out owner-private/samples/before                 # all 8 natives, en + hi
    python scripts/sample_reports.py --out owner-private/samples/after --set young --lang en
    python scripts/sample_reports.py --out ... --no-pdf                                 # answers JSON only

Runs on a throwaway in-memory database. The profile of each native (scripts/sample_natives.py) is applied only when
the Kundali model has the profile fields.
"""
import argparse
import json
import os
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
os.chdir(ROOT)
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "astroproj.settings")


def setup():
    import logging
    import django
    django.setup()
    logging.disable(logging.INFO)
    from django.db import connection
    connection.creation.create_test_db(verbosity=0, autoclobber=True)


def make(native, place=None):
    """A saved Kundali for one native. ``place`` is the printed place of birth; by default it comes from
    sample_natives.PLACES. The name is never used as the place."""
    import sample_natives as sn
    from core.kundali_calculator import KundaliCalculator
    from core.models import Kundali
    from core.utils.geo import localize_birth, timezone_for
    from core.view_kundali import save_dashas_to_database
    key, name, when, lat, lon, kind, profile = native
    tz = timezone_for(lat, lon)
    local = localize_birth(datetime.strptime(when, "%Y-%m-%d %H:%M"), tz, lon)
    d = KundaliCalculator(local, lat, lon, local.utcoffset().total_seconds() / 3600).calculate_all_data()
    place = place or sn.PLACES.get(key) or f"{lat:.4f}, {lon:.4f}"
    if place == name:
        raise ValueError(f"place of birth for {key} equals the name")
    k = Kundali(name=name, birth_date=local.replace(tzinfo=None), birth_place=place, birth_lat=lat, birth_lon=lon,
                birth_timezone=tz, kundali_type=kind, planetary_positions=d["d1_chart"],
                divisional_charts=d["divisional_charts"], houses=d["houses"], ascendant=d["ascendant"],
                dashas=d["structured_dashas"], gunmilan={})
    for field, value in profile.items():
        if hasattr(k, field):
            setattr(k, field, value)
    k.save()
    save_dashas_to_database(k, d["structured_dashas"])
    return k


def main():
    import sample_natives as sn
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--set", choices=("all", "famous", "young"), default="all")
    ap.add_argument("--lang", default="en,hi")
    ap.add_argument("--no-pdf", action="store_true")
    args = ap.parse_args()
    setup()
    import pytz
    from core.pdf import kundali_report as kr
    now = pytz.timezone("Asia/Kolkata").localize(datetime.strptime(sn.REPORT_DATE, "%Y-%m-%d").replace(hour=12))
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    natives = {"all": sn.ALL, "famous": sn.FAMOUS, "young": sn.YOUNG}[args.set]
    for native in natives:
        k = make(native)
        data = kr.collect(k, now)
        life = kr.life_answers(k, data, now)
        (out / f"{native[0]}-answers.json").write_text(json.dumps(life, ensure_ascii=False, indent=1, default=str),
                                                       encoding="utf-8")
        if not args.no_pdf:
            for lang in args.lang.split(","):
                pdf = kr.build(k, lang=lang, licensee="Sample check", email="sample@example.com",
                               order_ref=f"SAMPLE-{native[0]}", now=now)
                (out / f"{native[0]}{'-hi' if lang == 'hi' else ''}.pdf").write_bytes(pdf)
        print("done", native[0], flush=True)


if __name__ == "__main__":
    main()
