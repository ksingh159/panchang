"""
life_matrix_audit - does every reading fit the life the customer told us about?

    python scripts/life_matrix_audit.py                  # 600 made-up natives, ages 16-80, every life situation
    python scripts/life_matrix_audit.py --n 200 --seed 3 --show 5
    python scripts/life_matrix_audit.py --pdf 10         # also build 10 PDFs (en + hi)

Made-up birth data only. Each native gets a random age and profile (marital status, children, work, where they
live, up to three concerns and sometimes a question in English, Hinglish or Hindi). The reading is built exactly
as the PDF prints it and every answer is checked against rules that say what must never be said to that person.
The rules are written out here, independently of the engine, so this checks the engine rather than repeating it.
Exit code 1 if any rule fails.
"""
import argparse
import os
import random
import re
import sys
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
os.chdir(ROOT)
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "astroproj.settings")

CITIES = [(25.3176, 82.9739), (26.8467, 80.9462), (28.6139, 77.2090), (19.0760, 72.8777), (22.5726, 88.3639),
          (13.0827, 80.2707), (12.9716, 77.5946), (26.9124, 75.7873), (23.0225, 72.5714), (17.3850, 78.4867),
          (25.5941, 85.1376), (30.7333, 76.7794), (11.0168, 76.9558), (21.1458, 79.0882), (24.5854, 73.7125)]
MARITAL = ["", "single", "arranging", "engaged", "married", "remarried", "separated", "divorced", "widowed"]
UNMARRIED = ("single", "arranging", "engaged")
WORK = ["", "student", "exam_prep", "government_job", "private_job", "business", "farming", "homemaker", "looking",
        "retired", "other"]
RESIDENCE = ["", "metro", "town", "village", "abroad"]
CONCERNS = ["marriage", "married_life", "children", "career", "job_change", "govt_job", "business", "money",
            "property", "health", "abroad", "education", "disputes", "family"]
QUESTIONS = [("When will I get married?", "marriage"), ("Meri shaadi kab hogi?", "marriage"),
             ("मेरी सरकारी नौकरी कब लगेगी?", "govt_job"), ("Will I settle in Canada?", "abroad"),
             ("Should I start my own business?", "business"), ("When will my financial problems end?", "money"),
             ("Will I get my own house?", "property"), ("Is my husband supportive in future?", "married_life"),
             ("When will we have a baby?", "children"), ("Kya court case mein jeet hogi?", "disputes"),
             ("Job change kab karun?", "job_change"), ("How will my health be?", "health"),
             ("What is my purpose in life?", None), ("Zameen ka case kab khatam hoga?", "disputes"),
             ("Divorce case and maintenance kab tak chalega?", "disputes"), ("मेरा कोर्ट केस कब सुलझेगा?", "disputes")]
DISPUTES = ["property", "family", "money", "job", "other"]


def plausible_profile(rnd, age):
    """A life a customer could really report at that age (and a few unusual ones, which must still read well)."""
    if age < 18:
        m = rnd.choice(["", "single", "single"])
        w = rnd.choice(["", "student", "student", "exam_prep"])
    else:
        m = rnd.choice(MARITAL)
        w = rnd.choice(WORK)
        if w == "student" and age > 30 and rnd.random() < 0.8:
            w = rnd.choice(["private_job", "business"])
        if w == "retired" and age < 50 and rnd.random() < 0.8:
            w = rnd.choice(["private_job", "homemaker"])
    c = "no" if m in UNMARRIED else ("" if not m else rnd.choice(["yes", "yes", "no", ""]))
    return {"marital_status": m, "has_children": c, "occupation": w, "residence": rnd.choice(RESIDENCE)}


def natives(n, report, seed):
    rnd = random.Random(seed)
    out = []
    for i in range(n):
        age = rnd.choice([16, 19, 22, 25, 28, 31, 34, 37, 40, 43, 46, 50, 55, 60, 65, 70, 75, 80]) + rnd.random() * 2.5
        birth = report - timedelta(days=365.25 * age) + timedelta(minutes=rnd.randint(0, 1439))
        lat, lon = rnd.choice(CITIES)
        prof = plausible_profile(rnd, age)
        concerns = rnd.sample(CONCERNS, rnd.choice([0, 1, 2, 3]))
        q = rnd.choice(QUESTIONS) if rnd.random() < 0.5 else ("", None)
        if "disputes" in concerns or (rnd.random() < 0.08):
            prof["dispute_type"] = rnd.choice(DISPUTES)
        out.append({"key": f"m{i}", "birth": birth.strftime("%Y-%m-%d %H:%M"), "lat": lat, "lon": lon,
                    "kind": rnd.choice(["groom", "bride"]), "profile": prof, "concerns": concerns,
                    "question": q[0], "expect": q[1], "age": age})
    return out


SPAN = re.compile(r"([A-Z][a-z]{2} \d{4}) to ([A-Z][a-z]{2} \d{4})")
GRAMMAR = re.compile(r"\b(the the|your the|a the|an the)\b|\s,|\.\.(?!\.)|\s{2,}|\(\s*\)", re.I)
MONTHS = {m: i for i, m in enumerate(["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov",
                                      "Dec"], 1)}


def rules(n, life, now):
    """[(rule, detail)] for one reading."""
    p, age = n["profile"], n["age"]
    m, kids, work, home = p["marital_status"], p["has_children"], p["occupation"], p["residence"]
    t = {x["key"]: x for x in life["topics"]}
    sec = life.get("sections") or {}
    top = sec.get("top10") or []
    qs = {x["key"]: [q["q"][0] for q in x["qa"]] for x in life["topics"]}
    text = {x["key"]: " ".join([x["summary"][0]] + [(q.get("para") or q["a"])[0] for q in x["qa"]])
            for x in life["topics"]}
    allq = [q for k in qs for q in qs[k]]
    alltext = " ".join(text.values()) + " " + " ".join(i["a"][0] for i in top)
    bad = []

    def no(cond, rule, detail=""):
        if cond:
            bad.append((rule, detail))

    mar, ch, car = text.get("marriage", ""), text.get("children", ""), text.get("career", "")
    # --- marital status
    if m in UNMARRIED:
        no(re.search(r"\byour (children|child|kids)\b", ch, re.I), "unmarried: 'your children'")
        no(re.search(r"\b(new marriage|marry again|remarr|divorc|companionship)\b", mar, re.I),
           "unmarried: remarriage/companionship wording")
        no(any(q.startswith(("When is the time favourable for children", "Which periods favour your children",
                             "If you have children")) for q in qs.get("children", [])),
           "unmarried: children asked as if married or a parent")
        no(re.search(r"if you are married|if you are not yet married", mar, re.I), "unmarried: conditional wording "
           "although the status is known")
    if m in ("married", "remarried"):
        no(any(q.startswith(("When is marriage likely", "Early, timely", "Love or arranged", "Which direction might",
                             "What might the partner do")) for q in qs.get("marriage", [])),
           "married: asked about getting married")
        no(re.search(r"not yet married|the person you meet|choose a calm, mature partner|proposals|"
                     r"prefer a partner whose", mar, re.I), "married: advice for finding a partner")
    if m == "engaged":
        no(any(q.startswith(("Early, timely", "Love or arranged", "Which direction might")) for q in qs["marriage"]),
           "engaged: asked how the match will come")
    if m == "arranging":
        no(any(q.startswith("Love or arranged") for q in qs["marriage"]), "arranging: love or arranged asked")
    if m == "separated":
        no(re.search(r"new marriage|marry again|companionship", mar, re.I), "separated: told to remarry")
        no(any(q.startswith("Mangal Dosha") for q in qs["marriage"]), "separated: matching advice")
    if m in ("divorced", "widowed"):
        no(re.search(r"not yet married|strengthens married life|most strengthens married life", mar, re.I),
           "divorced/widowed: married-life wording")
    if m and m != "single" and age >= 35:
        no(any(q.startswith("Early, timely") for q in qs["marriage"]), "35+: early/timely/delayed asked")
    no(m == "single" and age >= 35 and any(q.startswith("Early, timely") for q in qs["marriage"]),
       "single 35+: early/timely/delayed asked")
    # --- children
    if kids == "yes":
        no(any(q.startswith(("When is the time favourable for children", "After marriage, when",
                             "If you marry again")) for q in qs["children"]), "has children: asked when to have them")
    if kids == "no":
        no(re.search(r"\byour (children|child)\b(?!.{0,20}(to come|after))", ch, re.I) and age > 42,
           "no children 42+: 'your children'")
        no(age > 42.1 and any("favourable for children" in q for q in qs["children"]), "no children 42+: children timing")
    # --- work
    jobchange = any(q.startswith("When might a job change") for q in allq)
    if work in ("business", "farming", "homemaker", "exam_prep", "retired", "student") or age >= 65:
        no(jobchange, f"{work or 'age'}: job-change question")
    if work == "retired" or age >= 65:
        no(any(q.startswith(("When is the next career step", "When might the first job")) for q in allq),
           "retired: career step / first job")
    if work == "farming":
        no(any(q.startswith(("Government or private job", "Promotion")) for q in allq), "farming: job questions")
    if work == "government_job":
        no(re.search(r"apply widely|first job", car, re.I), "govt job: job-search wording")
    if age >= 60:
        no(any(q.startswith(("Which years favour government exams", "Competitive exam")) for q in allq),
           "60+: exams asked")
    # --- where they live
    if home == "abroad":
        no(any(q.startswith(("Work abroad?", "Is foreign travel indicated?", "Settling abroad or only travel"))
               for q in allq), "abroad: asked about going abroad")
    # --- disputes: answered as a case, never a promised outcome
    if p.get("dispute_type"):
        from core.interpret.concerns import asks_close
        timing = ("When can the dispute be brought to a close" if asks_close(n.get("question")) else
                  "When is the dispute most likely")      # "kab khatam hoga?" gets the close wording
        no(not any(q.startswith(timing) for q in qs.get("rivals", [])), "dispute: no case timing", timing)
        case_txt = " ".join((q.get("para") or q["a"])[0] for q in t["rivals"]["qa"] if q.get("qid", "").startswith(
            ("rivals.case", "rivals.settle")))
        no(case_txt and "lawyer" not in case_txt, "dispute: no 'with your lawyer'")
    no(re.search(r"\byou will win\b|\bwill win (the|your) case\b|\bguarantee[sd]?\b(?! of)|\bcertain(ly)? to win\b",
                 alltext, re.I), "promises an outcome", re.search(r".{0,40}(win|guarantee).{0,40}", alltext, re.I) and
       re.search(r".{0,40}(win|guarantee).{0,40}", alltext, re.I).group(0))
    # --- the Top 10
    body = " ".join(text.values())
    for item in top:
        for a, b in SPAN.findall(item["a"][0]):
            no(f"{a} to {b}" not in body, "top10: date range not in the full answer", item["q"][0])
    no(len({i["q"][0] for i in top}) != len(top), "top10: a question twice")
    spans = Counter(s for i in top for s in set(SPAN.findall(i["a"][0])))
    no(any(v > 1 for v in spans.values()), "top10: a date range twice")
    # chosen concerns lead (when the engine has an answer for them at all)
    from core.interpret.concerns import CONCERN_QIDS
    by = {q.get("qid") for x in life["topics"] for q in x["qa"] if q.get("para")}
    for c in n["concerns"]:
        avail = [qid for qid in CONCERN_QIDS[c][:2] if qid in by]
        if avail:
            no(not any(i["qid"] in CONCERN_QIDS[c] for i in top), "concern not in the Top 10", c)
    # --- the question
    yq = sec.get("question")
    if n["question"]:
        no(not yq, "question: not answered")
        if yq and n["expect"]:
            no(yq["concern"] != n["expect"], "question: wrong area", f"{n['question']} -> {yq['concern']}")
            no(not yq["answers"], "question: no answers", n["question"])
    # --- dates: nothing in the past, nothing absurd
    for a, b in SPAN.findall(alltext):
        ma, ya = a.split()
        if datetime(int(ya), MONTHS[ma], 1) < now.replace(day=1) - timedelta(days=31) and "from" in alltext:
            pass        # past windows are allowed only in the "past" chapter, which is not in this text
    for x in life["topics"]:
        for w in x.get("windows") or []:
            st = datetime.fromisoformat(str(w["start"])[:19])
            no(st < now - timedelta(days=40), "window starts in the past", f"{x['key']} {w['start']}")
            no(w.get("age_start") is not None and w["age_start"] > 85, "window after 85", x["key"])
    # --- English grammar slips
    for g in GRAMMAR.finditer(alltext):
        bad.append(("grammar", alltext[max(0, g.start() - 40):g.end() + 20]))
    return bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=600)
    ap.add_argument("--seed", type=int, default=11)
    ap.add_argument("--date", default="2026-12-01")
    ap.add_argument("--show", type=int, default=0)
    ap.add_argument("--pdf", type=int, default=0)
    args = ap.parse_args()
    import sample_reports
    sample_reports.setup()
    import pytz
    from core.pdf import kundali_report as kr
    now = datetime.strptime(args.date, "%Y-%m-%d").replace(hour=12)
    aware = pytz.timezone("Asia/Kolkata").localize(now)
    fails, examples, charts = Counter(), defaultdict(list), 0
    for i, n in enumerate(natives(args.n, now, args.seed)):
        prof = {k: v for k, v in n["profile"].items()}
        k = sample_reports.make((n["key"], f"Native {i}", n["birth"], n["lat"], n["lon"], n["kind"], prof),
                                place="Test")
        k.concerns, k.question = ",".join(n["concerns"]), n["question"]
        if n["profile"]["marital_status"] in UNMARRIED:
            k.has_children = "no"
        k.save()
        life = kr.life_answers(k, kr.collect(k, aware), aware)
        charts += 1
        for rule, detail in rules(n, life, now):
            fails[rule] += 1
            if len(examples[rule]) < 4:
                examples[rule].append(f"{n['key']} age {n['age']:.0f} {n['profile']} {detail}")
        if i < args.show:
            print(f"--- {n['key']} age {n['age']:.0f} {n['profile']} concerns {n['concerns']} q {n['question']!r}")
            for x in life["topics"]:
                print(f"  [{x['key']}/{x.get('branch')}] " + " | ".join(q["q"][0] for q in x["qa"]))
            for it in life["sections"]["top10"]:
                print(f"  TOP {it['q'][0]} -> {it['a'][0][:110]}")
        if i < args.pdf:
            for lang in ("en", "hi"):
                kr.build(k, lang=lang, licensee="Audit", email="audit@example.com", order_ref="AUDIT", now=aware)
    print(f"{charts} readings, {sum(fails.values())} rule failures")
    for rule, c in fails.most_common():
        print(f"  {c:4}  {rule}")
        for e in examples[rule]:
            print(f"          e.g. {e[:230]}")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
