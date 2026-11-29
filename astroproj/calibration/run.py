"""
Calibration harness (docs/engine-upgrade-plan.md, phase 6).

    python calibration/run.py                    # the dev set (calibration/charts.json, 27 charts)
    python calibration/run.py --set holdout      # the held-out set (15 charts); see calibration/README.md

Only `--set holdout` may read the held-out file (core/tests.py CalibrationTests checks that). Each set writes its
own tables and results unless --out / --json are given.

For every chart it rebuilds the kundali with the same engine the report uses, then, per topic, takes EVERY
Antardasha of the life and marks it
    favourable   the timing rule of the report (life_questions.Reading.periods): the Mahadasha and Antardasha lords
                 score 2 points as lords of the topic's houses and 1 point as its occupants/karakas; a period needs
                 2 points with the Antardasha lord itself taking part ("strong" = 3 points or more)
    difficult    the Antardasha lord rules the 6th, 8th or 12th house, or sits there weak, while the Mahadasha or
                 Antardasha lord carries the topic. For health the report's own "extra care" windows (6th and 8th
                 lords) are used.
Each dated event is then checked: positive events against the favourable periods, setbacks against the difficult
ones. The random baseline for an event is the share of that person's life span (age 15 to death or the report
date, at most 90) covered by the same kind of period: a random date would land inside with that probability.
Hit rate is compared with the mean baseline; p is a one-sided binomial test with the mean baseline as p0.

Nothing here changes the engine. Weights are changed only if a factor clearly fails across many charts (see
docs/calibration-results.md for what was and was not changed).
"""
import argparse
import json
import math
import os
import statistics
import sys
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
os.chdir(ROOT)
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "astroproj.settings")

REPORT_DATE = datetime(2026, 11, 28, 12)
TOPICS = ("marriage", "career", "business", "wealth", "children", "property", "education", "foreign", "health",
          "rivals")
YEAR = 365.25
SETS = {"dev": ("calibration/charts.json", "calibration/tables.md", "calibration/results.json"),
        "holdout": ("calibration/holdout.json", "calibration/holdout-tables.md", "calibration/holdout-results.json")}


def load_charts(which):
    """The charts of one set. The held-out file is read here and nowhere else, and only for --set holdout."""
    if which not in SETS:
        raise ValueError(f"unknown set {which!r}")
    return json.loads(Path(SETS[which][0]).read_text(encoding="utf-8"))["charts"]


def timing_planets(r, topic):
    """(primary, secondary) planets of a topic, exactly as the topic functions in core/utils/life_questions.py pass
    them to Reading.periods()."""
    occ = r.occupants
    if topic == "marriage":
        karakas = ["Venus"] + (["Jupiter"] if r.kind == "bride" else [])
        return [r.lord(7), r.lord(2)], karakas + occ(7)
    if topic == "career":
        return [r.lord(10), r.lord(11)], occ(10) + ["Sun", "Mercury", "Jupiter", "Saturn"]
    if topic == "business":
        return [r.lord(7), r.lord(10), r.lord(11)], ["Mercury"] + occ(7) + occ(11)
    if topic == "wealth":
        return [r.lord(2), r.lord(11)], ["Jupiter"] + occ(11) + occ(2)
    if topic == "rivals":
        return [r.lord(6)], occ(6) + ["Mars"]
    if topic == "property":
        return [r.lord(4)], ["Moon", "Mars", "Venus"] + occ(4)
    if topic == "children":
        return [r.lord(5)], ["Jupiter"] + occ(5)
    if topic == "education":
        return [r.lord(4), r.lord(5)], ["Mercury", "Jupiter"]
    if topic == "foreign":
        return [r.lord(12), r.lord(9)], ["Rahu"]
    if topic == "health":
        return [r.lord(6), r.lord(8)], occ(6) + occ(8)
    raise KeyError(topic)


def antardashas(r):
    out = []
    for block in r.dashas:
        md = (block.get("mahadasha") or {}).get("planet")
        for ad in block.get("antardashas") or []:
            if ad.get("start_date") and ad.get("end_date"):
                out.append((md, ad["planet"], ad["start_date"], ad["end_date"]))
    return out


def periods(r, topic):
    """{"favourable": [(s, e, score)], "strong": [...], "difficult": [...]} over the whole life."""
    from core.interpret.judge import strength_value
    prim, sec = timing_planets(r, topic)
    prim, sec = set(prim), set(sec) - set(prim)
    pts = lambda p: 2 if p in prim else 1 if p in sec else 0
    dust = {r.lord(6), r.lord(8), r.lord(12)}
    fav, strong, hard = [], [], []
    for md, ad, s, e in antardashas(r):
        score = pts(md) + pts(ad)
        if score >= 2 and pts(ad):
            fav.append((s, e, score))
            if score >= 3:
                strong.append((s, e, score))
        weak_dust = r.house_of(ad) in (6, 8, 12) and ad in ("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus",
                                                              "Saturn") and strength_value(r, ad) <= -0.5
        if (ad in dust or weak_dust) and (pts(md) or pts(ad)):
            hard.append((s, e, 0))
    if topic == "health":                       # the report's own "extra care" windows
        hard = fav
    return {"favourable": fav, "strong": strong, "difficult": hard}


def inside(d, wins):
    return any(s <= d < e for s, e, _ in wins)


def coverage(wins, lo, hi):
    total = (hi - lo).total_seconds()
    if total <= 0:
        return 0.0
    covered, reach = 0.0, lo                 # merge overlaps so no stretch is counted twice
    for s, e, _ in sorted(wins):
        a, b = max(s, reach, lo), min(e, hi)
        if b > a:
            covered += (b - a).total_seconds()
            reach = b
    return min(1.0, covered / total)


def binom_p(k, n, p):
    """One-sided P(X >= k) for X ~ Binomial(n, p)."""
    if n == 0:
        return 1.0
    return sum(math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k, n + 1))


def build_reading(chart, now):
    import sample_reports
    from core.pdf import kundali_report as kr
    from core.utils import life_questions
    b = chart["birth"]
    native = (chart["key"], chart["name"], b["local"], b["lat"], b["lon"], chart.get("kundali_type", "groom"), {})
    k = sample_reports.make(native, place=b.get("place"))
    data = kr.collect(k, now)
    planets = data["planets"]
    signs = {n: planets[n]["sign"] for n in kr.ORDER}
    lons = {n: planets[n]["lon"] for n in kr.ORDER}
    life_questions._prep_swe()
    r = life_questions.Reading(signs=signs, lons=lons, asc=data["asc_sign"], asc_lon=data["asc_lon"],
                               dashas=data["dashas"], birth=data["birth"], now=now, kind=chart.get("kundali_type"),
                               mangal=(data["doshas"].get("mangal") or {}).get("mangal"), yogas=data["yogas"],
                               asc_shift=kr.lagna_shift(k))
    return r, data


def score_chart(chart, now):
    r, data = build_reading(chart, now)
    birth = r.birth
    death = next((datetime.strptime(e["date"], "%Y-%m-%d") for e in chart["events"] if e["event_type"] == "death"),
                 None)
    lo = birth + timedelta(days=YEAR * 15)
    hi = min(death or now.replace(tzinfo=None), birth + timedelta(days=YEAR * 90))
    per = {t: periods(r, t) for t in TOPICS}
    rows = []
    for e in chart["events"]:
        if e["event_type"] not in ("positive", "setback"):
            continue
        d = datetime.strptime(e["date"], "%Y-%m-%d")
        if not lo <= d <= hi:
            continue
        t = e["topic"]
        kind = "favourable" if e["event_type"] == "positive" else "difficult"
        row = {"chart": chart["key"], "group": chart["group"], "rodden": chart["rodden"], "topic": t,
               "event_type": e["event_type"], "date": e["date"], "what": e["what"],
               "hit": inside(d, per[t][kind]), "coverage": round(coverage(per[t][kind], lo, hi), 3),
               "hit_strong": inside(d, per[t]["strong"]) if kind == "favourable" else None,
               "coverage_strong": round(coverage(per[t]["strong"], lo, hi), 3) if kind == "favourable" else None,
               "in_favourable": inside(d, per[t]["favourable"]),
               "coverage_favourable": round(coverage(per[t]["favourable"], lo, hi), 3)}
        rows.append(row)
    # the Jupiter-Saturn double transit (the report uses it to mark the best marriage window)
    for house, topic in ((7, "marriage"), (10, "career")):
        months, d = [], datetime(lo.year, lo.month, 15)
        while d <= hi:
            months.append((d, bool(r.double_transit({"start": d, "end": d}, house))))
            d = (d.replace(day=1) + timedelta(days=32)).replace(day=15)
        on = {(m.year, m.month) for m, ok in months if ok}
        cov = len(on) / len(months) if months else 0.0
        for x in rows:
            if x["topic"] == topic and x["event_type"] == "positive":
                dd = datetime.strptime(x["date"], "%Y-%m-%d")
                x["dt_hit"] = (dd.year, dd.month) in on
                x["dt_coverage"] = round(cov, 3)
    judgements = {t: r.judge(t) for t in ("marriage", "career", "business", "wealth", "children", "property",
                                           "education", "foreign", "health", "rivals")}
    verdicts = {t: {"score": j["score"], "label": j["label"], "stability": j["stability"]["score"],
                    "promise": j["promise"]["score"]} for t, j in judgements.items()}
    return rows, verdicts


def summarise(rows, key=None, strong=False):
    if key:
        rows = [x for x in rows if key(x)]
    hit_k, cov_k = ("hit_strong", "coverage_strong") if strong else ("hit", "coverage")
    rows = [x for x in rows if x[hit_k] is not None]
    n = len(rows)
    if not n:
        return {"n": 0}
    hits = sum(1 for x in rows if x[hit_k])
    base = statistics.mean(x[cov_k] for x in rows)
    return {"n": n, "hits": hits, "hit_rate": round(hits / n, 3), "baseline": round(base, 3),
            "lift": round((hits / n) / base, 2) if base else None, "p": round(binom_p(hits, n, base), 3)}


def report(rows, verdicts, charts):
    lines = []
    def table(title, groups, strong=False):
        lines.append(f"### {title}")
        lines.append("")
        lines.append("| Set | Events | Hits | Hit rate | Window coverage (random baseline) | Lift | p (one-sided) |")
        lines.append("|---|---|---|---|---|---|---|")
        for name, fn in groups:
            s = summarise(rows, fn, strong)
            if not s["n"]:
                lines.append(f"| {name} | 0 | | | | | |")
                continue
            lines.append(f"| {name} | {s['n']} | {s['hits']} | {s['hit_rate']:.0%} | {s['baseline']:.0%} | "
                         f"{s['lift']} | {s['p']} |")
        lines.append("")
    pos = lambda x: x["event_type"] == "positive"
    neg = lambda x: x["event_type"] == "setback"
    table("Positive events inside favourable periods (all favourable periods, 2+ points)",
          [("All charts", pos), ("AA only", lambda x: pos(x) and x["rodden"] == "AA"),
           ("Indian", lambda x: pos(x) and x["group"] == "indian"), ("Other", lambda x: pos(x) and x["group"] == "other")]
          + [(t, (lambda t: lambda x: pos(x) and x["topic"] == t)(t)) for t in TOPICS])
    table("Positive events inside strong periods only (3+ points)",
          [("All charts", pos), ("AA only", lambda x: pos(x) and x["rodden"] == "AA")]
          + [(t, (lambda t: lambda x: pos(x) and x["topic"] == t)(t)) for t in TOPICS], strong=True)
    table("Setbacks inside difficult periods",
          [("All charts", neg), ("AA only", lambda x: neg(x) and x["rodden"] == "AA"),
           ("Indian", lambda x: neg(x) and x["group"] == "indian"), ("Other", lambda x: neg(x) and x["group"] == "other")]
          + [(t, (lambda t: lambda x: neg(x) and x["topic"] == t)(t)) for t in TOPICS])
    for topic in ("marriage", "career"):
        dts = [x for x in rows if x["topic"] == topic and x.get("dt_hit") is not None]
        if dts:
            k = sum(1 for x in dts if x["dt_hit"])
            base = statistics.mean(x["dt_coverage"] for x in dts)
            lines.append(f"Jupiter-Saturn double transit on the {'7th' if topic == 'marriage' else '10th'} house or its "
                         f"lord, {topic} positives: {k} of {len(dts)} ({k / len(dts):.0%}) in a double-transit month "
                         f"against {base:.0%} of months (lift {((k / len(dts)) / base) if base else 0:.2f}, "
                         f"p {binom_p(k, len(dts), base):.3f}).")
            lines.append("")
    # setbacks that fall inside FAVOURABLE periods (should be no more than the coverage)
    s_in = [x for x in rows if neg(x)]
    if s_in:
        k = sum(1 for x in s_in if x["in_favourable"])
        base = statistics.mean(x["coverage_favourable"] for x in s_in)
        lines.append(f"Setbacks that fall inside favourable periods: {k} of {len(s_in)} ({k / len(s_in):.0%}) against "
                     f"a coverage of {base:.0%}. A useful timing rule would put fewer setbacks there than the coverage.")
        lines.append("")
    return lines


def verdict_check(rows, verdicts):
    """Do charts with a setback in a topic have a lower judgement score (or stability) for it?"""
    lines = ["### Verdicts against outcomes (descriptive only)", "",
             "| Topic | Charts with a setback: mean score / stability | Charts with only positive events: mean score / stability |",
             "|---|---|---|"]
    for t in ("marriage", "career", "health", "rivals"):
        bad = {x["chart"] for x in rows if x["topic"] == t and x["event_type"] == "setback"}
        good = {x["chart"] for x in rows if x["topic"] == t and x["event_type"] == "positive"} - bad
        def m(keys, field):
            vals = [verdicts[k][t][field] for k in keys if k in verdicts]
            return f"{statistics.mean(vals):+.2f}" if vals else "-"
        lines.append(f"| {t} (n={len(bad)} / {len(good)}) | {m(bad, 'score')} / {m(bad, 'stability')} | "
                     f"{m(good, 'score')} / {m(good, 'stability')} |")
    lines.append("")
    return lines


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", choices=tuple(SETS), default="dev", dest="which",
                    help="dev (default) or holdout; the held-out set is for a final check only, never for tuning")
    ap.add_argument("--out", help="tables file (default: per set)")
    ap.add_argument("--json", help="results file (default: per set)")
    args = ap.parse_args(argv)
    out = args.out or SETS[args.which][1]
    out_json = args.json or SETS[args.which][2]
    import sample_reports
    sample_reports.setup()
    import pytz
    now = pytz.timezone("Asia/Kolkata").localize(REPORT_DATE)
    charts = load_charts(args.which)
    rows, verdicts = [], {}
    for c in charts:
        rws, v = score_chart(c, now)
        rows += rws
        verdicts[c["key"]] = v
        print("scored", c["key"], len(rws), flush=True)
    Path(out_json).write_text(json.dumps({"rows": rows, "verdicts": verdicts}, indent=1, default=str),
                              encoding="utf-8")
    body = report(rows, verdicts, charts) + verdict_check(rows, verdicts)
    Path(out).write_text(f"# Calibration tables (generated by calibration/run.py --set {args.which})\n\n"
                         + "\n".join(body), encoding="utf-8")
    print("\n".join(body))


if __name__ == "__main__":
    main()
