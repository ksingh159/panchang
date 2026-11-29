# Calibration dataset (engine upgrade, Phase 6)

**Status (29 Nov 2026):** 42 charts rated AA/A, split into a dev set (`charts.json`, 27 charts) and a held-out set
(`holdout.json`, 15 charts). Harness in `run.py`. `docs/calibration-results.md` reports the single run over all 42
charts made before the split (no weight was changed in it, so the held-out charts have been scored once but never used
to tune anything). `tables.md` / `results.json` are now the **dev set only** (27 charts, run 29 Nov 2026 after the
one-strength-scale change); that change left every dev result identical to the same run on the code before it:
positive events in favourable periods 42 of 88 (lift 1.11, p 0.21), career 28 of 43 (lift 1.16), marriage 6 of 21
(lift 0.86), setbacks in difficult periods 12 of 41 (lift 0.93).

    python calibration/run.py                    # dev set -> tables.md, results.json
    python calibration/run.py --set holdout      # held-out set -> holdout-tables.md, holdout-results.json

## Dev / held-out split

Any future tuning is done on the dev set only. The held-out set is run once, at the end, to check that a change
that helped on dev also helps on charts it was never fitted to. `core/tests.py` (`CalibrationTests`) fails if any
code or config other than `calibration/run.py` names `holdout.json`, or if `run.py` opens it without `--set holdout`.

- **Seed:** `20261129`. **Method:** charts grouped by (`group`, `rodden`); 15 held-out places shared out in
  proportion to group size (largest remainder); within each group the keys are sorted, shuffled with
  `random.Random(20261129)` (one generator, groups taken in sorted order), and the first n are held out. Chart order
  in both files is the original order; each chart's block is unchanged.

| Group | Charts | Held out | Held-out keys |
|---|---|---|---|
| indian, A | 13 | 5 | gavaskar, madhuri, nehru, salman, srk |
| indian, AA | 5 | 2 | rajiv, sanjay_gandhi |
| other, A | 9 | 3 | churchill, clinton, jackie |
| other, AA | 15 | 5 | elizabeth2, grace_kelly, hemingway, jobs, kamala_harris |

| Set | Charts | Indian / other | AA / A | Scored events (positive / setback) |
|---|---|---|---|---|
| dev (`charts.json`) | 27 | 11 / 16 | 13 / 14 | 129 (88 / 41) |
| held out (`holdout.json`) | 15 | 7 / 8 | 7 / 8 | 67 (45 / 22) |

Jobs is in the held-out set (logged in `notes.md` during Phase 3; not chosen, it fell there by the seed). New charts
go into `charts.json` unless a new split is made and recorded here.

AstroDatabank blocks automated reading, so the birth data and Rodden ratings were taken from astrotheme.com (which
republishes them with the time source) and the events from Wikipedia; the file's `sources` give both URLs per chart.
The file format is the one below, with `{"_about": ..., "charts": [...]}` around the list, plus `group` (indian /
other), `sources`, `events_note`, and `precision: "month"` for month-only dates (scored on the 15th). Deaths are
recorded as `event_type: "death"` only to end the life span; they are never scored.

Purpose: test the judgement layer's windows against real, dated life events, per topic, against a random baseline.
Nothing here is used at report time. Weights in `core/interpret/config/weights.json` stay "provisional" until this
harness has 50-100 charts with reliable birth times (Rodden AA or A).

## File format: `calibration/charts.json`

```json
[
  {
    "key": "example",
    "name": "Name as published",
    "birth": {"local": "1961-07-01 19:45", "lat": 52.829, "lon": 0.515, "timezone": "Europe/London"},
    "rodden": "A",
    "birth_time_source": "where the time comes from, and any disputed alternatives",
    "kundali_type": "bride",
    "events": [
      {"date": "1981-07-29", "topic": "marriage", "event_type": "positive", "what": "marriage", "source": "..."},
      {"date": "1992-12-09", "topic": "marriage", "event_type": "setback", "what": "formal separation", "source": "..."}
    ]
  }
]
```

- `topic`: one of the judgement topics (marriage, career, business, wealth, children, property, education, foreign,
  health, rivals).
- `event_type`: `positive` (marriage, child, job start, promotion, purchase, move abroad, award ...) or **`setback`**
  (job loss, business failure, separation or divorce, serious accident, legal defeat ...). Health events are recorded
  only as public, non-diagnostic facts (e.g. "major surgery reported"); never infer illness.
- Dates to the day where known; use the first of the month when only the month is known and say so in `what`.

## What Phase 6 measures

For each topic and event type:
- **positive events** should fall inside windows the engine marks favourable for that topic more often than a random
  window of the same total length would;
- **setbacks** should fall inside windows marked difficult (or outside favourable ones) more often than random.

Report hit rates with the random baseline and the number of events, per topic. With few charts the result is noise;
the report must say so rather than tune weights to famous charts.
