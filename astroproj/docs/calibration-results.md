# Calibration results (engine upgrade, phase 6)

Run on 29 Nov 2026 with `python calibration/run.py` (report date 28 Nov 2026). Full tables:
`calibration/tables.md`; every scored event with its hit and baseline: `calibration/results.json`.

**Short version: the timing rules do not beat chance by a margin that means anything on this data set.** Positive
events fall inside "favourable" periods 45% of the time, against 42% for a random date (lift 1.07, p = 0.27). The
brief's target (hit rate 75-85% with window coverage at most 25-30%) is not met by any rule tested. Career is the
only topic with a hint of signal. No weight was changed, because no factor failed clearly enough across many charts
to justify it, and tuning on these 42 charts would only fit noise.

## Data

- **Source.** AstroDatabank blocks automated reading (a browser-check page), so birth data and Rodden ratings were
  read from astrotheme.com, which republishes the Rodden rating and the time source for each chart. Dated events are
  from the English Wikipedia article of each person.
- **42 charts rated AA (23) or A (19):** 18 Indian (born in India or Indian public figures) and 24 others. The brief
  asked for 40-50 with about half Indian; 43% Indian is as close as the AA/A pool allowed. 72 candidates were
  checked; 30 were dropped for a lower rating or no birth time (list below).
- **196 scored events** (133 positive, 63 setbacks), 3-6 per chart. Year-only events were dropped; month-only dates
  are scored on the 15th. Deaths are used only to end the life span and are never scored.
- **Data quality caveat.** Events were extracted by a fetch agent; for long articles many came from a summary rather
  than a verbatim read (each chart's `events_note` says which). Spot-check before relying on any single date.
  Several Indian "A" ratings are "from memory or autobiography" with an astrology-site contributor, which is weaker
  than a birth record.

Dropped (rating below A, or no time): Mahatma Gandhi (C), Rabindranath Tagore (DD), Sri Aurobindo (B),
**Amitabh Bachchan (DD; astrotheme gives 15:00, our sample report uses 16:00)**, Lata Mangeshkar (B), Ravi Shankar
(C), J. Krishnamurti (B), Satyajit Ray (C), Narendra Modi (DD), Morarji Desai (C), A. B. Vajpayee (C), Srinivasa
Ramanujan (B), Kishore Kumar (B), Paramahansa Yogananda (C), Mother Teresa (DD), Zubin Mehta (B), Aishwarya Rai (C),
Aamir Khan (C), Ramana Maharshi (B), Rajinikanth (B), Sathya Sai Baba (XX), Norah Jones (C), John Lennon (DD); no
time (X): A. P. J. Abdul Kalam, Freddie Mercury, Virat Kohli, Mukesh Ambani, Sridevi, Deepika Padukone, Rekha,
Manmohan Singh; no astrotheme page: Homi Bhabha, Dhirubhai Ambani, Raj Kapoor, Lal Bahadur Shastri, Rahul Gandhi,
Priyanka Gandhi, Osho, Kapil Dev, Sri Sri Ravi Shankar, J. Jayalalithaa, Kiran Bedi.

## Method

For every chart the same engine as the report is rebuilt, and every Antardasha of the life is classified per topic:

- **favourable** = the report's own timing rule (`Reading.periods`): Mahadasha and Antardasha lords score 2 as lords
  of the topic's houses and 1 as occupants or karakas; 2+ points with the Antardasha lord taking part. "Strong" =
  3+ points.
- **difficult** = the Antardasha lord rules the 6th, 8th or 12th (or sits there weak) while one of the two lords
  carries the topic; for health, the report's "extra care" windows.

Positive events are checked against favourable periods and setbacks against difficult ones. The **random baseline**
is the share of the person's life span (age 15 to death or the report date, at most 90) covered by that kind of
period; that is the chance a random date lands inside. **Lift** = hit rate / baseline; **p** = one-sided binomial
test against the mean baseline. With ~16 rows per table, about one p below 0.05 is expected by chance alone.

## Results

### Positive events in favourable periods

| Set | Events | Hit rate | Coverage (baseline) | Lift | p |
|---|---|---|---|---|---|
| All charts | 133 | 45% | 42% | 1.07 | 0.27 |
| AA only | 65 | 43% | 41% | 1.05 | 0.42 |
| Indian | 55 | 47% | 45% | 1.06 | 0.40 |
| Other | 78 | 44% | 40% | 1.09 | 0.31 |
| Career | 66 | 64% | 54% | 1.18 | 0.07 |
| Marriage | 30 | 23% | 33% | 0.71 | 0.91 |
| Children | 14 | 14% | 19% | 0.76 | 0.77 |
| Foreign | 10 | 30% | 29% | 1.04 | 0.59 |
| Business | 7 | 57% | 50% | 1.14 | 0.51 |
| Wealth, property, education, rivals | 1-2 each | - | - | - | too few events |

Strong periods only (3+ points): 19% hit rate against 18% coverage (lift 1.05). Narrowing the windows lowers
coverage to the target range but the hit rate falls with it, so there is no gain.

### Setbacks in difficult periods

| Set | Events | Hit rate | Coverage (baseline) | Lift | p |
|---|---|---|---|---|---|
| All charts | 63 | 35% | 33% | 1.07 | 0.39 |
| AA only | 29 | 34% | 34% | 1.01 | 0.56 |
| Career | 26 | 62% | 42% | 1.46 | 0.04 |
| Marriage | 13 | 15% | 32% | 0.48 | 0.96 |
| Health | 12 | 25% | 27% | 0.94 | 0.66 |
| Rivals | 10 | 0% | 17% | 0.00 | 1.00 |

Setbacks inside favourable periods: 40% against 38% coverage, so favourable periods do not protect against
setbacks either.

### Other checks

- **Jupiter-Saturn double transit** (used by the report to mark the best marriage window): 13 of 30 marriage
  positives fall in a double-transit month against 33% of months (lift 1.33, p = 0.14); career 38% against 32%
  (lift 1.17, p = 0.20). Suggestive for marriage, not significant.
- **Verdicts against outcomes** (descriptive only): charts with a career setback have a lower mean career score
  (+1.20) than charts with only career positives (+1.79), and lower stability (+0.58 against +1.09), which is the
  expected direction. For marriage the direction is reversed (charts with a divorce or separation score +0.56,
  others +0.37) on 11 against 16 charts.

## What was changed, and why not more

**No weight and no timing rule was changed.** The brief allows changes only for factors that clearly fail across many
charts. The clearest negative result, marriage timing (7 of 30 against an expected 10), is not statistically
distinguishable from chance (one-sided p for doing this much worse than chance = 0.18), and the marriage verdict reversal
rests on 27 charts. Changing either now would be fitting this sample. Notes for the owner:

1. The report's timing windows should keep being described as "periods that support" rather than predictions of a
   date; this data does not support stronger wording. The current text already says so.
2. Career timing and the career verdict are the most promising parts; marriage timing is the weakest. If more data
   confirms the marriage result, the first thing to test is giving the double transit more weight in marriage timing,
   and the Upapada and Venus dasha a larger role, on a held-out set rather than these charts.
3. 42 charts and ~200 events are too few for per-topic conclusions (most topics have under 15 events). The harness
   takes more charts without changes: add them to `calibration/charts.json` (prefer AA, birth-record times) and
   re-run.
4. Weights in `core/interpret/config/weights.json` stay `"status": "provisional"`.
