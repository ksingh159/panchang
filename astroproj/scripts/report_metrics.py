"""
report_metrics - measure the "Your Questions Answered" text of the kundali report (docs/engine-upgrade-plan.md).

    python scripts/report_metrics.py                        # the 8 sample natives (scripts/sample_natives.py)
    python scripts/report_metrics.py --set famous|young     # one group
    python scripts/report_metrics.py --pdf-time             # also time one English PDF build per chart
    python scripts/report_metrics.py --from-json owner-private/samples/before   # saved *-answers.json files
    python scripts/report_metrics.py --json
    python scripts/report_metrics.py --birth "Name|1990-05-17 06:30|25.3176|82.9739|groom"

It runs the same engine the PDF prints from (kundali_report.collect + life_answers) on a throwaway in-memory database.
Metrics:
    answers            question/answer pairs per chart (from phase 4 the long paragraph is measured)
    words              average / min / max words per answer (English)
    repeated           share of answer sentences that appear word for word in two or more charts
    age_inappropriate  future windows outside a sensible age for the question asked: first marriage after 45 (70 if
                       the native said they are single), having children after 42, studies after 30, job or first
                       job after 65, anything after 85
    wrongly_removed    windows the ungated engine found inside the sensible age range for the question asked, but
                       which the life-stage gate dropped (should be 0)
    contradictions     verdict pairs shown side by side without a reconciling sentence: job-vs-business, and a
                       good/strong headline whose own varga check "weakens the promise"
    top10_window_max   the most Top 10 answers that print the same dated window (final review: at most 2)
    repeated_in_topic  sentences said twice inside one topic, ignoring dates, ages and planet names (should be 0)
    remedy_count_off   topics that name a remedy other than exactly once (should be 0)
    smooth_conflicts   topics whose opening calls the path smooth while one of its answers reports friction,
                       strain or a testing phase (should be 0)
    senior_questions   at 60+ with no profile: competitive-exam questions, a marriage window phrased for marriage
                       or partnership, or an "if you have children" window; at 70+ also "start or expand" business
                       (should be 0)
    pdf_seconds        wall time of one English PDF build (with --pdf-time)
The age ranges here are written out independently of core/interpret/config/life_stages.json on purpose, so this
script checks the gate rather than repeating it.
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
sys.path.insert(0, str(ROOT / "scripts"))
os.chdir(ROOT)
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "astroproj.settings")

# (topic, branch) -> sensible age range at the start of a window; None branch = any branch of that topic
SENSIBLE = {
    ("marriage", "first_marriage"): (21, 45), ("marriage", "first_marriage_if"): (21, 45),
    ("marriage", "first_marriage_single"): (21, 70),
    ("children", "having"): (22, 42), ("children", "having_if"): (22, 42),
    ("education", "studies"): (0, 30),
    ("career", "job"): (18, 65), ("career", "first_job"): (18, 65), ("career", "job_search"): (18, 65),
    ("marriage", "family_harmony"): (18, 85), ("children", "grandchildren"): (18, 85), ("business", "manage"): (18, 85),
}
ANY_MAX = 85
FRICTION = re.compile(r"\b(friction|strain|strained|testing|tense|tension|demanding|uneven|obstacles?|harsh)\b", re.I)
SPAN = re.compile(r"[A-Z][a-z]{2} \d{4} to [A-Z][a-z]{2} \d{4}")
# before phase 2 the topics had no branch: these are the questions they asked then
LEGACY_LIMITS = {"marriage": 45, "children": 42, "education": 30, "career": 65}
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


def sentences(text):
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if len(s.strip().split()) >= 4]


def sensible(topic, branch):
    return SENSIBLE.get((topic, branch), (0, ANY_MAX))


def chart_metrics(name, life, birth, now):
    """Metrics for one chart's answers. ``birth`` and ``now`` are naive datetimes."""
    answers, late, removed, contra = [], [], [], []
    topics = {t["key"]: t for t in life["topics"]}
    for t in life["topics"]:
        answers += [(q.get("para") or q["a"])[0] for q in t["qa"]]      # phase 4: the paragraph when present
        if "windows" in t:                                   # phase 2 onwards: structured windows with ages
            lo, hi = sensible(t["key"], t.get("branch"))
            for w in t["windows"]:
                if w["age_start"] is not None and (w["age_start"] > hi or w["age_start"] > ANY_MAX):
                    late.append(f"{t['key']}/{t.get('branch')}: window at age {w['age_start']:.0f}")
            kept = {(w["md"], w["end"]) for w in t["windows"]}
            for w in t.get("windows_raw", []):
                age_end = w["age_end"] if w["age_end"] is not None else 0
                inside = w["age_start"] is not None and w["age_start"] <= hi and age_end >= lo
                if inside and (w["md"], w["end"]) not in kept:
                    removed.append(f"{t['key']}/{t.get('branch')}: window {w['start']}..{w['end']} "
                                   f"(age {w['age_start']:.0f}) dropped")
        elif t["key"] in LEGACY_LIMITS:                     # before phase 2: parse the timing text
            starts = {datetime(int(y1), MONTHS[m1], 1) for line in t["timing"]
                      for m1, y1, m2, y2 in WINDOW.findall(line[0])}
            for start in sorted(starts):
                age = (start - birth).days / 365.25
                if start > now and age > LEGACY_LIMITS[t["key"]]:
                    late.append(f"{t['key']}: window at age {age:.0f}")
    career, business = topics.get("career"), topics.get("business")
    if career and business:
        job = next((q["a"][0] for q in career["qa"] if q["q"][0].startswith("Job or independent")), "")
        apt = business["summary"][0]
        if job.lower().startswith("employment (a job) suits better") and any(g in apt.split(";")[0] for g in GOOD):
            contra.append("job-vs-business: job suits better, yet business aptitude rated good/strong")
        if job.lower().startswith("independent work") and "need for patience" in apt.split(";")[0]:
            contra.append("job-vs-business: independent work favoured, yet business aptitude weak")
    # structural checks on the judgement layer (phase 3 onwards)
    for t in life["topics"]:
        j = t.get("judgement")
        if not j:
            continue
        varga = next((f for f in j["factors"] if f["key"].startswith("varga_")), None)
        d1 = next((f for f in j["factors"] if f["key"].startswith("d1_")), None)
        if varga and varga["value"] < 0 and j["label"] in ("strong", "good"):
            if not j.get("varga_note"):
                contra.append(f"{t['key']}: headline {j['label']} with a weak varga and no explanation")
            if d1 and d1["value"] < 0.75:
                contra.append(f"{t['key']}: varga cap not applied (birth chart not very strong)")
    recs = {t["key"]: {x["pair"]: x for x in t.get("reconciliations", [])} for t in life["topics"]}
    if "career" in topics and "business" in topics and "judgement" in topics["career"]:
        verdicts = {key: recs.get(key, {}).get("job_vs_business", {}).get("verdict") for key in ("career", "business")}
        if not all(verdicts.values()):
            contra.append("job-vs-business: no combined verdict")
        elif verdicts["career"] != verdicts["business"]:
            contra.append("job-vs-business: career and business answers give different verdicts")
        cj, wj = topics["career"]["judgement"], topics.get("wealth", {}).get("judgement")
        if wj and abs(cj["score"] - wj["score"]) >= 1.5 and "career_vs_wealth" not in recs.get("wealth", {}):
            contra.append("career-vs-wealth: large gap without an explanation")
    for key, varga in VARGA_FOR.items():
        t = topics.get(key)
        if t and "judgement" not in t and any(varga in w[0] and "weakens the promise" in w[0] for w in t["why"]) and \
                any(g in t["summary"][0] for g in GOOD):
            contra.append(f"{key}: headline good/strong while the {varga} check weakens the promise")
    out = {"name": name, "answers": len(answers), "answer_texts": answers, "words": [len(a.split()) for a in answers],
           "age_inappropriate": late, "wrongly_removed": removed, "contradictions": contra}
    out.update(review_metrics(life, birth, now))
    return out


def review_metrics(life, birth, now):
    """The final PDF review's acceptance checks (Nov 2026)."""
    from core.interpret.compose import remedy_sentences, sentence_key, sentences as split
    age = (now - birth).days / 365.25 if birth else None
    top = (life.get("sections") or {}).get("top10") or []
    spans = {}
    for item in top:
        if item["qid"].startswith("dashas."):          # a dasha's own span is not a timing window
            continue
        for sp in set(SPAN.findall(item["a"][0])):
            spans[sp] = spans.get(sp, 0) + 1
    repeated, remedy_off, smooth, senior = [], [], [], []
    for t in life["topics"]:
        texts = ([t["opening"][0]] if t.get("opening") else []) + [q["para"][0] for q in t["qa"] if q.get("para")]
        seen = set()
        for text in texts:
            for sen in split(text):
                if len(sen.split()) >= 4:
                    key = sentence_key(sen)
                    if key in seen:
                        repeated.append(f"{t['key']}: {sen[:80]}")
                    seen.add(key)
        if texts:
            n = sum(len(remedy_sentences(x)) for x in texts)
            if n != 1:
                remedy_off.append(f"{t['key']}: {n} remedies")
        path = (t.get("opening_meta") or {}).get("path")
        answers = " ".join(q["para"][0] for q in t["qa"] if q.get("para"))
        hit = FRICTION.search(answers)
        if path == "smooth" and hit:
            smooth.append(f"{t['key']}: smooth path, but '{hit.group(0)}' in an answer")
        if age is not None and age >= 60:
            qtext = " ".join(q["q"][0] + " " + (q.get("para") or q["a"])[0] for q in t["qa"])
            if any(q.get("qid") in ("rivals.exams", "career.exams") for q in t["qa"]):
                senior.append(f"{t['key']}: competitive-exam question at {age:.0f}")
            if t["key"] == "marriage" and t.get("branch") in ("first_marriage_if", "harmony_if"):
                senior.append(f"marriage: {t['branch']} window at {age:.0f} with no profile")
            if t["key"] == "marriage" and re.search(r"supports? marriage or (a close )?partnership", qtext):
                senior.append(f"marriage: a 'supports marriage' window at {age:.0f}")
            if t["key"] == "children" and (t.get("branch") in ("having_if", "welfare_if") or
                                           "If you have children" in qtext):
                senior.append(f"children: an 'if you have children' window at {age:.0f}")
            if age >= 70 and t["key"] == "business" and "start or expand" in qtext:
                senior.append(f"business: 'start or expand' at {age:.0f}")
    for item in top:
        if age is not None and age >= 60 and item["qid"] in ("rivals.exams", "career.exams"):
            senior.append(f"top10: {item['qid']} at {age:.0f}")
    return {"top10_window_max": max(spans.values()) if spans else 0, "repeated_in_topic": repeated,
            "remedy_count_off": remedy_off, "smooth_conflicts": smooth, "senior_questions": senior}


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
        "wrongly_removed_windows": sum(len(c.get("wrongly_removed", [])) for c in charts),
        "contradictions": sum(len(c["contradictions"]) for c in charts),
        "pdf_seconds": [c.get("pdf_seconds") for c in charts if "pdf_seconds" in c],
        "top10_window_max": max((c.get("top10_window_max", 0) for c in charts), default=0),
        "repeated_in_topic": sum(len(c.get("repeated_in_topic", [])) for c in charts),
        "remedy_count_off": sum(len(c.get("remedy_count_off", [])) for c in charts),
        "smooth_conflicts": sum(len(c.get("smooth_conflicts", [])) for c in charts),
        "senior_questions": sum(len(c.get("senior_questions", [])) for c in charts),
    }


def main():
    import sample_natives as sn
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--set", choices=("all", "famous", "young"), default="all")
    ap.add_argument("--birth", action="append", help='"Name|YYYY-MM-DD HH:MM|lat|lon|groom-or-bride[|place]"')
    ap.add_argument("--date", default=sn.REPORT_DATE)
    ap.add_argument("--from-json", help="directory of saved <key>-answers.json files (scripts/sample_reports.py)")
    ap.add_argument("--pdf-time", action="store_true")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--no-gate", action="store_true", help="show every question and window for every chart")
    args = ap.parse_args()
    now = datetime.strptime(args.date, "%Y-%m-%d").replace(hour=12)
    natives = {"all": sn.ALL, "famous": sn.FAMOUS, "young": sn.YOUNG}[args.set]
    if args.birth:
        natives = [(f"custom{i}", b.split("|")[0], b.split("|")[1], float(b.split("|")[2]), float(b.split("|")[3]),
                    b.split("|")[4], {}) for i, b in enumerate(args.birth)]
        places = {f"custom{i}": (b.split("|") + [""])[5] or None for i, b in enumerate(args.birth)}
    else:
        places = {}
    charts = []
    if args.from_json:
        for key, name, when, *_ in natives:
            path = Path(args.from_json) / f"{key}-answers.json"
            if path.exists():
                charts.append(chart_metrics(name, json.loads(path.read_text(encoding="utf-8")),
                                            datetime.strptime(when, "%Y-%m-%d %H:%M"), now))
    else:
        setup()
        import pytz
        import sample_reports
        from core.pdf import kundali_report as kr
        aware = pytz.timezone("Asia/Kolkata").localize(now)
        for native in natives:
            k = sample_reports.make(native, place=places.get(native[0]))
            data = kr.collect(k, aware)
            c = chart_metrics(native[1], kr.life_answers(k, data, aware, gate=not args.no_gate),
                              data["birth"].replace(tzinfo=None), now)
            if args.pdf_time:
                t0 = time.time()
                kr.build(k, lang="en", licensee="Metrics", email="metrics@example.com", order_ref="METRICS", now=aware)
                c["pdf_seconds"] = round(time.time() - t0, 1)
            charts.append(c)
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
    print(f"  wrongly removed          {summary['wrongly_removed_windows']} relevant windows")
    print(f"  contradictions           {summary['contradictions']} unreconciled pairs")
    print(f"  Top 10 window reuse      at most {summary['top10_window_max']} answers share one window")
    print(f"  repeated in a topic      {summary['repeated_in_topic']} sentences")
    print(f"  remedy count off         {summary['remedy_count_off']} topics")
    print(f"  smooth-path conflicts    {summary['smooth_conflicts']} topics")
    print(f"  60+/70+ questions        {summary['senior_questions']} unsuitable questions")
    if summary["pdf_seconds"]:
        print(f"  PDF build (en)           {summary['pdf_seconds']} s")
    for c in charts:
        for line in (c["age_inappropriate"] + c.get("wrongly_removed", []) + c["contradictions"] +
                     c.get("repeated_in_topic", []) + c.get("remedy_count_off", []) + c.get("smooth_conflicts", []) +
                     c.get("senior_questions", [])):
            print(f"    {c['name']}: {line}")


if __name__ == "__main__":
    main()
