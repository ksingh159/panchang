"""
window_audit - how good are the dated windows the reading prints?

    python scripts/window_audit.py                 # 60 made-up natives aged 20-45 on the report date
    python scripts/window_audit.py --n 120 --json

Made-up birth data only (no real people). For each chart it builds the same answers the PDF prints
(kundali_report.collect + life_answers, sections.top10) and counts:
    short_best         a topic's best window lasting under MIN_MONTHS (default 6) months
    marriage_children  children's best window identical to (or overlapping) marriage's best window
    children_first     children's best window starting before marriage's, while the marriage answer is still
                       "if not yet married" (no marital status, or single)
    career_job         "next career step" and "job change" printing the same first window
    top10_repeat       Top 10 answers printing a date range already printed by another Top 10 answer
"""
import argparse
import json
import os
import random
import sys
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
os.chdir(ROOT)
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "astroproj.settings")

CITIES = [(25.3176, 82.9739), (26.8467, 80.9462), (28.6139, 77.2090), (19.0760, 72.8777), (22.5726, 88.3639),
          (13.0827, 80.2707), (12.9716, 77.5946), (26.9124, 75.7873), (23.0225, 72.5714), (17.3850, 78.4867)]
SPAN_RE = None


def natives(n, report, seed):
    rnd = random.Random(seed)
    out = []
    for i in range(n):
        age = rnd.uniform(20, 45)
        birth = report - timedelta(days=365.25 * age) + timedelta(minutes=rnd.randint(0, 1439))
        lat, lon = rnd.choice(CITIES)
        kind = rnd.choice(["groom", "bride"])
        out.append((f"n{i}", f"Native {i}", birth.strftime("%Y-%m-%d %H:%M"), lat, lon, kind, {}))
    return out


def months(w):
    return (w["end"] - w["start"]).days / 30.44


def main():
    import re
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=60)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--date", default="2026-12-01")
    ap.add_argument("--min-months", type=float, default=6)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--show", type=int, default=0, help="print the Top 10 of the first N charts")
    args = ap.parse_args()
    import sample_reports
    sample_reports.setup()
    import pytz
    from core.pdf import kundali_report as kr
    now = datetime.strptime(args.date, "%Y-%m-%d").replace(hour=12)
    aware = pytz.timezone("Asia/Kolkata").localize(now)
    span = re.compile(r"([A-Z][a-z]{2} \d{4}) to ([A-Z][a-z]{2} \d{4})")
    c = Counter()
    examples = {}
    lengths = []
    for idx, native in enumerate(natives(args.n, now, args.seed)):
        k = sample_reports.make(native, place="Test")
        data = kr.collect(k, aware)
        life = kr.life_answers(k, data, aware)
        r_windows = {t["key"]: t.get("windows") or [] for t in life["topics"]}
        c["charts"] += 1
        for key, ws in r_windows.items():
            if ws:
                c["topics_with_window"] += 1
                first = ws[0]
                m = (datetime.fromisoformat(str(first["end"])[:10]) - datetime.fromisoformat(str(first["start"])[:10])).days / 30.44
                lengths.append(m)
                if m < args.min_months:
                    c["short_best"] += 1
                    examples.setdefault("short_best", []).append(f"{native[0]} {key}: {first['start']}..{first['end']}")
        mw, cw = r_windows.get("marriage") or [], r_windows.get("children") or []
        topics = {t["key"]: t for t in life["topics"]}
        if mw and cw:
            c["both_marriage_children"] += 1
            m0, c0 = mw[0], cw[0]
            if (str(m0["start"])[:7], str(m0["end"])[:7]) == (str(c0["start"])[:7], str(c0["end"])[:7]):
                c["marriage_children"] += 1
                examples.setdefault("marriage_children", []).append(f"{native[0]}: {m0['start']}..{m0['end']}")
            br = topics["marriage"].get("branch", "")
            if br.startswith("first_marriage") and str(c0["start"]) < str(m0["start"]):
                c["children_first"] += 1
                examples.setdefault("children_first", []).append(
                    f"{native[0]} m {str(m0['start'])[:10]}..{str(m0['end'])[:10]} c {str(c0['start'])[:10]}..{str(c0['end'])[:10]} n_c={len(cw)}")
        if mw and topics["marriage"].get("branch", "").startswith("first_marriage"):
            birth = datetime.strptime(native[2], "%Y-%m-%d %H:%M")
            age_now = (now - birth).days / 365.25
            age_at = (datetime.fromisoformat(str(mw[0]["start"])[:19]) - birth).days / 365.25
            if age_now < 32 and age_at > 36:
                c["marriage_late"] += 1
                examples.setdefault("marriage_late", []).append(f"{native[0]} age {age_now:.0f} -> {age_at:.0f}")
            if age_now < 32:
                c["young_unmarried"] += 1
        career = topics.get("career")
        if career:
            jobs = next((q for q in career["qa"] if q.get("qid") == "career.jobs"), None)
            step = (career.get("windows") or [None])[0]
            jw = ((jobs or {}).get("facts") or {}).get("windows") or []
            if step and jw:
                c["both_career_job"] += 1
                if str(jw[0]["start"])[:7] == str(step["start"])[:7] and str(jw[0]["end"])[:7] == str(step["end"])[:7]:
                    c["career_job"] += 1
        top = (life.get("sections") or {}).get("top10") or []
        seen = Counter()
        for item in top:
            for s in set(span.findall(item["a"][0])):
                seen[s] += 1
        c["top10_repeat"] += sum(v - 1 for v in seen.values() if v > 1)
        if idx < args.show:
            print(f"--- {native[0]} born {native[2]} ({native[5]})")
            for n, item in enumerate(top, 1):
                print(f" {n:2}. {item['q'][0]}\n     {item['a'][0]}")
    lengths.sort()
    summary = {k: v for k, v in c.items()}
    summary["best_window_months_median"] = round(lengths[len(lengths) // 2], 1) if lengths else None
    summary["best_window_months_p10"] = round(lengths[len(lengths) // 10], 1) if lengths else None
    if args.json:
        print(json.dumps({"summary": summary, "examples": {k: v[:8] for k, v in examples.items()}}, indent=1))
    else:
        for k in ("charts", "topics_with_window", "short_best", "both_marriage_children", "marriage_children",
                  "children_first", "young_unmarried", "marriage_late", "both_career_job", "career_job", "top10_repeat", "best_window_months_median",
                  "best_window_months_p10"):
            print(f"  {k:24} {summary.get(k, 0)}")
        for k, v in examples.items():
            print(f"  e.g. {k}: " + "; ".join(v[:4]))


if __name__ == "__main__":
    main()
