"""
Export the judgement layer for review (docs/engine-upgrade-plan.md, phase 3).

    python scripts/export_judgements.py                       # -> owner-private/review/phase3-judgements.md
    python scripts/export_judgements.py --no-gate --out ...

For each sample native and each topic: score (-3..+3), label, confidence (and why it was lowered), the top factors
with weight, value and contribution, the varga sentence and any reconciliation sentence. Weights are provisional
(core/interpret/config/weights.json) until the Phase 6 calibration.
"""
import argparse
import os
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
os.chdir(ROOT)
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "astroproj.settings")


def main():
    import sample_natives as sn
    import sample_reports
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="owner-private/review/phase3-judgements.md")
    ap.add_argument("--no-gate", action="store_true")
    args = ap.parse_args()
    sample_reports.setup()
    import pytz
    from core.interpret.judge import weights
    from core.pdf import kundali_report as kr
    now = pytz.timezone("Asia/Kolkata").localize(datetime.strptime(sn.REPORT_DATE, "%Y-%m-%d").replace(hour=12))
    out = [f"# Judgement layer review (phase 3)", "",
           f"Report date {sn.REPORT_DATE}. Weights: `core/interpret/config/weights.json`, status "
           f"**{weights()['status']}** (first guesses, not tuned to these charts). Score is -3..+3: strong >= 2, "
           f"good >= 0.75, mixed > -0.75, otherwise 'needs patience'. Factor value is -1..+1; contribution = "
           f"weight x value. Age gate {'OFF (every question shown)' if args.no_gate else 'on'}.", ""]
    for native in sn.ALL:
        k = sample_reports.make(native)
        data = kr.collect(k, now)
        life = kr.life_answers(k, data, now, gate=not args.no_gate)
        age = (now.replace(tzinfo=None) - data["birth"].replace(tzinfo=None)).days / 365.25
        prof = ", ".join(f"{a}={b}" for a, b in native[6].items() if b) or "no profile"
        lagna = data["asc_lon"] % 30
        out += [f"## {native[1]} (age {age:.0f}; {prof}; Lagna at {lagna:.2f}° of its sign)", ""]
        for t in life["topics"]:
            j = t.get("judgement")
            if not j:
                continue
            conf = j["confidence"] + (f" ({'; '.join(j['confidence_reasons'])})" if j["confidence_reasons"] else "")
            out.append(f"**{t['title'][0]}** - score {j['score']:+.2f}, {j['label']}, confidence {conf}"
                       + (f", branch {t['branch']}" if t.get("branch") else ""))
            for f in j["top"]:
                out.append(f"- {f['key']}: weight {f['weight']}, value {f['value']:+.2f}, contribution "
                           f"{f['contribution']:+.2f} - {f['text'][0]}")
            if j["varga_note"]:
                out.append(f"- *Varga:* {j['varga_note'][0]}")
            for x in t.get("reconciliations", []):
                out.append(f"- *Reconciled ({x['pair']}):* {x['text'][0]}")
            out.append("")
    path = Path(args.out)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(out), encoding="utf-8")
    print("wrote", path)


if __name__ == "__main__":
    main()
