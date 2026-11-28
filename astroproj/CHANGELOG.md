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
