"""
report_metrics - measure the "Your Questions Answered" text of the kundali report (docs/engine-upgrade-plan.md).

    python scripts/report_metrics.py                       # the four sample natives, English, report date 28 Nov 2026
    python scripts/report_metrics.py --pdf-time            # also time one full PDF build per chart
    python scripts/report_metrics.py --json                # machine-readable
    python scripts/report_metrics.py --birth "Name|1990-05-17 06:30|25.3176|82.9739|groom"

It runs the same engine the PDF prints from (kundali_report.collect + life_answers) on a throwaway in-memory database,
so it never touches the real one. Metrics:
    answers              number of question/answer pairs per chart
    words                average / min / max words per answer (English)
    repeated             share of answer sentences that appear word for word in two or more charts
    age_inappropriate    future windows outside a sensible age: first marriage after 45, children after 42,
                         studies after 30, job/promotion after 65
    contradictions       verdict pairs shown side by side without a reconciling sentence:
                         job-vs-business, and a good/strong headline whose own varga check "weakens the promise"
                         (marriage/D9, career/D10, children/D7, property/D4)
    pdf_seconds          wall time of one English PDF build (with --pdf-time)
"""
import argparse
import json
import os
import re
import statistics
import sys
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "astroproj.settings")

SAMPLES = [
    ("Princess Diana", "1961-07-01 19:45", 52.8290, 0.5150, "bride"),
    ("Barack Obama", "1961-08-04 19:24", 21.3069, -157.8583, "groom"),
    ("Steve Jobs", "1955-02-24 19:15", 37.7749, -122.4194, "groom"),
    ("Amitabh Bachchan", "1942-10-11 16:00", 25.4358, 81.8463, "groom"),
]
AGE_LIMITS = {"marriage": 45, "children": 42, "education": 30, "career": 65}    # latest sensible start age
MONTHS = {m: i for i, m in enumerate(["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov",
                                      "Dec"], 1)}
WINDOW = re.compile(r"([A-Z][a-z]{2}) (\d{4}) - ([A-Z][a-z]{2}) (\d{4})")
GOOD = ("strong support", "good support")
VARGA_FOR = {"marriage": "Navamsha", "career": "Dashamsha", "children": "Saptamsha", "property": "Chaturthamsha"}


def setup():
    import logging
    import django
    django.setup()
    logging.disable(logging.INFO)
    from django.db import connection
    connection.creation.create_test_db(verbosity=0, autoclobber=True)


def make_kundali(name, when, lat, lon, kind):
    from core.kundali_calculator import KundaliCalculator
    from core.models import Kundali
    from core.utils.geo import localize_birth, timezone_for
    from core.view_kundali import save_dashas_to_database
    tz = timezone_for(lat, lon)
    local = localize_birth(datetime.strptime(when, "%Y-%m-%d %H:%M"), tz, lon)
    d = KundaliCalculator(local, lat, lon, local.utcoffset().total_seconds() / 3600).calculate_all_data()
    k = Kundali.objects.create(name=name, birth_date=local.replace(tzinfo=None), birth_place=name, birth_lat=lat,
                               birth_lon=lon, birth_timezone=tz, kundali_type=kind,
                               planetary_positions=d["d1_chart"], divisional_charts=d["divisional_charts"],
                               houses=d["houses"], ascendant=d["ascendant"], dashas=d["structured_dashas"], gunmilan={})
    save_dashas_to_database(k, d["structured_dashas"])
    return k


def sentences(text):
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if len(s.strip().split()) >= 4]


def chart_metrics(k, now, pdf_time=False):
    from core.pdf import kundali_report as kr
    data = kr.collect(k, now)
    life = kr.life_answers(k, data, now)
    birth = data["birth"].replace(tzinfo=None)
    answers, late, contra = [], [], []
    topics = {t["key"]: t for t in life["topics"]}
    for t in life["topics"]:
        for q in t["qa"]:
            answers.append(q["a"][0])
        limit = AGE_LIMITS.get(t["key"])
        if limit:
            starts = {datetime(int(y1), MONTHS[m1], 1) for line in t["timing"]
                      for m1, y1, m2, y2 in WINDOW.findall(line[0])}        # a window named twice counts once
            for start in sorted(starts):
                if start <= now.replace(tzinfo=None):
                    continue
                age = (start - birth).days / 365.25
                if age > limit:
                    late.append(f"{t['key']}: window at age {age:.0f}")
    # contradictions
    career, business = topics.get("career"), topics.get("business")
    if career and business:
        job = next((q["a"][0] for q in career["qa"] if q["q"][0].startswith("Job or independent")), "")
        apt = business["summary"][0]
        if job.lower().startswith("employment (a job) suits better") and any(g in apt.split(";")[0] for g in GOOD):
            contra.append("job-vs-business: job suits better, yet business aptitude rated good/strong")
        if job.lower().startswith("independent work") and "need for patience" in apt.split(";")[0]:
            contra.append("job-vs-business: independent work favoured, yet business aptitude weak")
    for key, varga in VARGA_FOR.items():
        t = topics.get(key)
        if not t:
            continue
        head = t["summary"][0]
        weak = any(varga in w[0] and "weakens the promise" in w[0] for w in t["why"])
        if weak and any(g in head for g in GOOD):
            contra.append(f"{key}: headline good/strong while the {varga} check weakens the promise")
    out = {"name": k.name, "answers": len(answers), "answer_texts": answers,
           "words": [len(a.split()) for a in answers], "age_inappropriate": late, "contradictions": contra}
    if pdf_time:
        t0 = time.time()
        kr.build(k, lang="en", licensee="Metrics", email="metrics@example.com", order_ref="METRICS", now=now)
        out["pdf_seconds"] = round(time.time() - t0, 1)
    return out


def summarise(charts):
    words = [w for c in charts for w in c["words"]]
    seen = {}
    for i, c in enumerate(charts):
        for a in c["answer_texts"]:
            for s in sentences(a):
                seen.setdefault(s, set()).add(i)
    total = sum(len(sentences(a)) for c in charts for a in c["answer_texts"])
    repeated = sum(1 for c in charts for a in c["answer_texts"] for s in sentences(a) if len(seen[s]) >= 2)
    return {
        "charts": len(charts),
        "answers_per_chart": [c["answers"] for c in charts],
        "words_avg": round(statistics.mean(words), 1) if words else 0,
        "words_min": min(words) if words else 0,
        "words_max": max(words) if words else 0,
        "repeated_sentence_pct": round(100 * repeated / total, 1) if total else 0,
        "age_inappropriate_windows": sum(len(c["age_inappropriate"]) for c in charts),
        "contradictions": sum(len(c["contradictions"]) for c in charts),
        "pdf_seconds": [c.get("pdf_seconds") for c in charts if "pdf_seconds" in c],
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--birth", action="append", help='"Name|YYYY-MM-DD HH:MM|lat|lon|groom-or-bride"')
    ap.add_argument("--date", default="2026-11-28", help="report date (default 2026-11-28)")
    ap.add_argument("--pdf-time", action="store_true")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    setup()
    import pytz
    now = pytz.timezone("Asia/Kolkata").localize(datetime.strptime(args.date, "%Y-%m-%d").replace(hour=12))
    people = [tuple(x if i in (0, 1, 4) else float(x) for i, x in enumerate(b.split("|"))) for b in args.birth] \
        if args.birth else SAMPLES
    charts = [chart_metrics(make_kundali(*p), now, args.pdf_time) for p in people]
    summary = summarise(charts)
    if args.json:
        print(json.dumps({"summary": summary, "charts": [{k: v for k, v in c.items() if k != "answer_texts"}
                                                         for c in charts]}, indent=1, ensure_ascii=False))
        return
    print(f"Report date {args.date}; {summary['charts']} charts")
    print(f"  answers per chart        {summary['answers_per_chart']}")
    print(f"  words per answer         avg {summary['words_avg']}, min {summary['words_min']}, max {summary['words_max']}")
    print(f"  repeated sentences       {summary['repeated_sentence_pct']}% appear in 2+ charts")
    print(f"  age-inappropriate        {summary['age_inappropriate_windows']} future windows")
    print(f"  contradictions           {summary['contradictions']} unreconciled pairs")
    if summary["pdf_seconds"]:
        print(f"  PDF build (en)           {summary['pdf_seconds']} s")
    for c in charts:
        for line in c["age_inappropriate"] + c["contradictions"]:
            print(f"    {c['name']}: {line}")


if __name__ == "__main__":
    main()
