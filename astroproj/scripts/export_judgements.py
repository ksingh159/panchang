"""
Export the judgement layer for review (docs/engine-upgrade-plan.md, phase 3).

    python scripts/export_judgements.py                       # -> owner-private/review/phase3-judgements.md
    python scripts/export_judgements.py --no-gate --out ...
    python scripts/export_judgements.py --compare owner-private/review/phase3-judgements-v1.md

For each sample native and each topic: score (-3..+3), label, promise and stability, confidence (and why it was
lowered), the top factors with weight, value and contribution (plus what a factor found, and "half" when a planet's
strength was split between both sides of job-vs-business), the varga sentence and any reconciliation sentence with
the factors it cites. Career and business also list the job-side factors. The planet-strength mapping is printed at
the top; with --compare, headline labels that changed are listed with old -> new.
"""
import argparse
import os
import re
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
os.chdir(ROOT)
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "astroproj.settings")


def factor_lines(j):
    out = []
    for f in j["top"]:
        extra = []
        if f.get("detail"):
            extra.append(f"found: {f['detail']}")
        if f.get("half"):
            extra.append("lord's strength split 50/50 (rules a house on the other side)")
        if f.get("promise") is not None:
            extra.append(f"promise part {f['promise']:+.2f}, stability part {f['stability']:+.2f}")
        out.append(f"- {f['key']}: weight {f['weight']}, value {f['value']:+.2f}, contribution {f['contribution']:+.2f}"
                   f" - {f['text'][0]}" + (f" [{'; '.join(extra)}]" if extra else ""))
    return out


def old_labels(path):
    labels, who = {}, None
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        m = re.match(r"## (.+?) \(", line)
        if m:
            who = m.group(1)
        m = re.match(r"\*\*(.+?)\*\* - score ([+-][\d.]+), (\w+)", line)
        if m and who:
            labels[(who, m.group(1))] = (m.group(3), float(m.group(2)))
    return labels


def main():
    import sample_natives as sn
    import sample_reports
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="owner-private/review/phase3-judgements.md")
    ap.add_argument("--no-gate", action="store_true")
    ap.add_argument("--compare", help="an earlier export, to list headline labels that changed")
    args = ap.parse_args()
    sample_reports.setup()
    import pytz
    from core.interpret.judge import STRENGTH_LABEL, weights
    from core.pdf import kundali_report as kr
    now = pytz.timezone("Asia/Kolkata").localize(datetime.strptime(sn.REPORT_DATE, "%Y-%m-%d").replace(hour=12))
    w = weights()
    out = ["# Judgement layer review (phase 3, revised)", "",
           f"Report date {sn.REPORT_DATE}. Weights: `core/interpret/config/weights.json`, status **{w['status']}** "
           f"(first guesses, not tuned to these charts). Score is -3..+3: strong >= 2, good >= 0.75, mixed > -0.75, "
           f"otherwise 'needs patience'. Factor value is -1..+1; contribution = weight x value. Age gate "
           f"{'OFF (every question shown; profile still applied)' if args.no_gate else 'on'}.", "",
           "**Planet strength mapping** (value used for every planet factor):", "",
           "| State | Value |", "|---|---|"]
    for state, (en, _hi) in STRENGTH_LABEL.items():
        out.append(f"| {en} | {w['planet_strength_values'][state]:+.2f} |")
    out += ["", "Rahu and Ketu: 0. Promise: high >= 1.5, moderate >= 0.25, else modest. Stability: smooth >= 0.25, "
            "uneven > -0.75, else demanding (minus 0.5 when the strongest positive and negative factors are both "
            ">= 0.5).", ""]
    changes = []
    old = old_labels(args.compare) if args.compare else {}
    for native in sn.ALL:
        k = sample_reports.make(native)
        data = kr.collect(k, now)
        life = kr.life_answers(k, data, now, gate=not args.no_gate)
        age = (now.replace(tzinfo=None) - data["birth"].replace(tzinfo=None)).days / 365.25
        prof = ", ".join(f"{a}={b}" for a, b in native[6].items() if b) or "no profile"
        shift = kr.lagna_shift(k)
        out += [f"## {native[1]} (age {age:.0f}; {prof}; Lagna at {data['asc_lon'] % 30:.2f}° of its sign, moves "
                f"{shift[0]:+.2f}° / {shift[1]:+.2f}° for -5 / +5 minutes)", ""]
        for t in life["topics"]:
            j = t.get("judgement")
            if not j:
                continue
            conf = j["confidence"] + (f" ({'; '.join(j['confidence_reasons'])})" if j["confidence_reasons"] else "")
            out.append(f"**{t['title'][0]}** - score {j['score']:+.2f}, {j['label']}, confidence {conf}"
                       + (f", branch {t['branch']}" if t.get("branch") else ""))
            out.append(f"- *Shape:* promise {j['promise']['score']:+.2f} ({j['promise']['label']}), stability "
                       f"{j['stability']['score']:+.2f} ({j['stability']['label']}) - \"{j['shape'][0]}\"")
            out += factor_lines(j)
            if t.get("judgement_job_side") and t["key"] == "career":
                js = t["judgement_job_side"]
                out.append(f"- *Job side (employment):* score {js['score']:+.2f}, {js['label']}")
                out += ["  " + line for line in factor_lines(js)]
            if j["varga_note"]:
                out.append(f"- *Varga ({j['varga_case']}):* {j['varga_note'][0]}")
            for x in t.get("reconciliations", []):
                cites = ", ".join(f"{c['side']} {c['role']}: {c['key']} {c['contribution']:+.2f}" for c in x.get("cited", []))
                out.append(f"- *Reconciled ({x['pair']}):* {x['text'][0]}" + (f" [cites {cites}]" if cites else ""))
            prev = old.get((native[1], t["title"][0]))
            if prev and prev[0] != j["label"]:
                changes.append(f"- {native[1]}, {t['title'][0]}: {prev[0]} ({prev[1]:+.2f}) -> {j['label']} "
                               f"({j['score']:+.2f})")
            out.append("")
    if args.compare:
        out[out.index("**Planet strength mapping** (value used for every planet factor):"):
            out.index("**Planet strength mapping** (value used for every planet factor):")] = \
            ["**Headline labels changed since the first export** (old -> new):", ""] + (changes or ["- none"]) + [""]
    path = Path(args.out)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(out), encoding="utf-8")
    print("wrote", path)
    for c in changes:
        print(c)


if __name__ == "__main__":
    main()
