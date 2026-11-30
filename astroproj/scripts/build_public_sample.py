"""
Build the free sample Complete Kundali Report linked from the Create Kundali page and the home page.

    python scripts/build_public_sample.py            # writes static/samples/kundali-report-sample(-hi).pdf

The native is made up (not a real person): the young25 birth data from sample_natives.py under the name
"Demo Profile". Rebuild after changes to the report or the engine so the sample matches what buyers get, then
commit the two PDFs (collectstatic picks them up on deploy).
Runs on a throwaway in-memory database, like sample_reports.py.
"""
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sample_reports as sr  # noqa: E402  (sets up the path and settings)

DEMO = ("demo", "Demo Profile", "2001-08-22 13:05", 26.8467, 80.9462, "bride",
        {"marital_status": "single", "has_children": "no", "occupation": "private_job"})
PLACE = "Lucknow, India"
OUT = sr.ROOT / "static" / "samples"


def main():
    sr.setup()
    import pytz
    from core.pdf import kundali_report as kr
    now = pytz.timezone("Asia/Kolkata").localize(datetime.now().replace(hour=12, minute=0, second=0, microsecond=0,
                                                                         tzinfo=None))
    OUT.mkdir(parents=True, exist_ok=True)
    k = sr.make(DEMO, place=PLACE)
    for lang in ("en", "hi"):
        pdf = kr.build(k, lang=lang, licensee="Sample report", email="free sample", order_ref="SAMPLE", now=now)
        path = OUT / f"kundali-report-sample{'-hi' if lang == 'hi' else ''}.pdf"
        path.write_bytes(pdf)
        print(path, len(pdf) // 1024, "KB", flush=True)


if __name__ == "__main__":
    main()
