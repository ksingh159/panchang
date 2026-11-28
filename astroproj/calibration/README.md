# Calibration dataset (engine upgrade, Phase 6)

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
