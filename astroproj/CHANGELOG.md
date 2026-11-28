# Changelog

## Kundali interpretation engine upgrade (in progress)
Plan: `docs/engine-upgrade-plan.md`. Metrics per phase: `docs/metrics-baseline.md`. Sample PDFs (before/after) are
kept outside git in `owner-private/samples/`.

### Phase 1 — golden tests and baseline (28 Nov 2026)
- `GoldenChartTests` lock the calculation layer for four sample natives (positions within 1″, Lagna, nakshatra,
  Mahadasha starts, D9/D10 signs); Diana matches the independent Swiss Ephemeris check exactly.
- `scripts/report_metrics.py` measures answer count and length, repeated sentences across charts, age-inappropriate
  windows, unreconciled contradictions and PDF build time.
- Baseline: 51 answers per chart, 14.9 words on average, 47.2% repeated sentences, 34 age-inappropriate windows,
  3 contradictions, 16–20 s per English PDF.

### Phase 2 — age and life-stage gate (28 Nov 2026)
- Optional profile on the kundali (marital status, children, occupation; each with "prefer not to say"), asked on the
  create-kundali form and the PDF checkout; migration `0023_kundali_profile`. It changes only the question branch
  and wording, never a calculation (tested).
- Life-stage gate: marriage (first marriage / married-life harmony / companionship, conditional wording when the
  profile is blank), children (having / welfare / family), education (studies / learning), career (first job /
  job / job search / legacy). Windows outside the branch's age range are clipped or dropped.
- Four made-up young natives (17, 25, 33, 45) added to the samples; `report_metrics` now also counts relevant
  windows wrongly removed.
- Metrics: age-inappropriate windows 34 → 0 (famous) and 14 → 0 (young); wrongly removed 0; PDF build 14–20 s.

### Phase 3 — judgement layer and reconciliation (28 Nov 2026)
- `core/interpret/judge.py`: per-topic score (-3..+3), label, confidence (high/medium/low) and ranked factors;
  weights in `core/interpret/config/weights.json` (status provisional until the Phase 6 calibration).
- A -1 divisional chart caps the headline at "mixed" unless the birth chart is very strong, with one explaining
  sentence (Diana's marriage / D9, Jobs's career / D10).
- `core/interpret/reconcile.py`: one combined job-vs-business verdict; career-vs-savings and marriage-vs-Upapada
  sentences when they differ.
- Confidence lowered near a sign edge, for ±5-minute varga flips and for factors pulling both ways; shown in every
  headline. `report_metrics --no-gate` runs every question for every chart: contradictions 0 there too.
- `scripts/export_judgements.py` writes the review file for checking before Phase 4.
