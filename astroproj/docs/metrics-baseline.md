# Report metrics — baseline and progress

Measured with `python scripts/report_metrics.py --pdf-time` on the four sample natives (Princess Diana, Barack
Obama, Steve Jobs, Amitabh Bachchan), English, report date 28 Nov 2026. Targets are the acceptance criteria in
`docs/engine-upgrade-plan.md`.

| Phase | Set | Answers/chart | Words per answer (avg / min / max) | Repeated sentences | Age-inappropriate windows | Relevant windows wrongly removed | Unreconciled contradictions | PDF build (s, en) |
|---|---|---|---|---|---|---|---|---|
| Target | | — | 80–150 avg | < 10% | 0 | 0 | 0 | well under 120 |
| Baseline (Phase 1) | famous | 51 | 14.9 / 1 / 44 | 47.2% | 34 | — | 3 | 16.7, 15.9, 20.3, 19.2 |
| Before Phase 2 | young (made up) | 51 | 13.9 / 1 / 44 | 49.6% | 14 | — | 8 | — |
| Phase 2 | famous | 46 | 15.3 / 1 / 55 | 42.8% | **0** | **0** | 2 | 19.0, 17.1, 14.3, 14.9 |
| Phase 2 | young (made up) | 54, 54, 50, 49 | 14.5 / 1 / 65 | 45.5% | **0** | **0** | 8 | 18.5, 18.0, 19.5, 19.1 |
| Phase 3 | famous | 46 | 16.0 / 1 / 71 | 43.1% | **0** | **0** | **0** | 15.3–19.2 (23–27 under parallel test load) |
| Phase 3 | young (made up) | 54, 54, 50, 49 | 15.7 / 1 / 65 | 44.8% | **0** | **0** | **0** | 15.5–22.2 (19–32 under load) |
| Phase 3, age gate OFF | famous | 54 | 16.6 / 1 / 64 | 44.8% | 62 (expected: gate off) | 0 | **0** | — |
| Phase 3, age gate OFF | young (made up) | 54 | 15.8 / 1 / 66 | 47.9% | 16 (expected: gate off) | 0 | **0** | — |
| Phase 3 review fixes | famous | 46 | 15.9 / 1 / 59 | 40.6% | **0** | **0** | **0** | 19.4–22.9 (under parallel test load) |
| Phase 3 review fixes | young (made up) | 54, 54, 50, 49 | 15.8 / 1 / 65 | 46.0% | **0** | **0** | **0** | 22.9–32.9 (under load) |
| Phase 3 review fixes, gate OFF | famous | 54 | 16.4 / 1 / 64 | 42.2% | 62 (expected) | 0 | **0** | — |
| Phase 3 review fixes, gate OFF | young (made up) | 54, 54, 53, 53 | 15.4 / 1 / 65 | 47.5% | 11 (expected) | 0 | **0** | — |

## Baseline findings
- **Contradictions (3):** Steve Jobs, job-vs-business ("employment suits better" while business aptitude is rated
  strong); Steve Jobs, career headline good while the D10 check weakens it; Princess Diana, marriage headline strong
  while the D9 check weakens it.
- **Age-inappropriate windows (34):** every sample native is over 60 on the report date, so marriage, children,
  education and job windows all fall at ages 68–108 (e.g. Amitabh Bachchan: career window at 108).
- **Calculation layer:** `GoldenChartTests` lock positions to 1″, Lagna, nakshatra, the first four Mahadasha starts
  and D9/D10 signs for all four natives. Diana matches the independent check in the brief exactly (Lagna Scorpio
  25°06′30″, Sun 16°20′46″, Moon 1°43′15″, Mars 8°19′43″, Mercury 9°53′04″, Jupiter 11°46′48″, Venus 1°04′58″,
  Saturn 4°29′49″, Rahu 4°51′28″).

## Phase 2 notes
- Life-stage gate (`core/interpret/stages.py`, `core/interpret/config/life_stages.json`): every topic's windows pass
  through a branch chosen from age and the optional profile; windows starting before the branch's lower age are
  clipped, later ones dropped. Age-inappropriate windows 34 → 0 (famous) and 14 → 0 (young).
- Relevant windows wrongly removed: 0. The young natives keep marriage at 25 (27–31), children at 33 (35–36),
  companionship at 45 (from now) and studies at 17 (age 20, which the ungated engine had hidden behind windows at
  37–39).
- Contradictions: Steve Jobs's job-vs-business pair disappeared because at 71 the career topic now asks the legacy
  question (no job/independent comparison). The rest (D9/D10/D4 vs headline, job vs business for the young
  natives) are Phase 3's reconciliation work.
- Words per answer barely moved and repeated sentences are unchanged: that is Phase 4 (narrative layer).

## Phase 3 notes
- Judgement layer (`core/interpret/judge.py`, weights in `core/interpret/config/weights.json`, status
  **provisional**, every weight labelled classical emphasis / tradition / report convention; not tuned to the
  sample charts). Score -3..+3, label, confidence, ranked factors.
- Varga rule: a -1 varga caps the headline at "mixed" unless the birth-chart house is very strong; one sentence
  says what happened (Diana: "The birth chart shows strong support for marriage, but the marriage chart (Navamsha,
  D9) shows it needs more effort, so the overall reading is mixed rather than strong"; Jobs's career likewise with
  D10).
- Reconciliation (`core/interpret/reconcile.py`): job vs business gives one combined verdict used in both the career
  and the business answers; career vs savings and marriage vs Upapada get an explaining sentence when they differ.
  Contradictions are 0 with the age gate on AND off (every question shown), so nothing was hidden to reach 0.
- Confidence: lowered one step each for a Lagna within 1 degree of a sign edge (Jobs: Leo 29.06 degrees), a varga
  factor that flips with a +/-5 minute birth time, and factors pulling both ways. Shown in every headline.
- Review export: `scripts/export_judgements.py` -> `owner-private/review/phase3-judgements.md` (and `-gate-off.md`).

## Phase 3 review fixes (A1-A5, B1-B7, C1-C2, F1)
Headline labels that changed (old -> new) and why:
- Obama, foreign: strong -> good. B2: only one independent foreign link (Lagna lord / 12th lord), so 0.5 instead of 1.0.
- Jobs, wealth: good -> mixed. A4: the 2nd house is mildly negative and D2 is +1, so D2 may not lift the headline above mixed.
- Jobs, children: good -> mixed. B6: Jupiter in an enemy's sign now -0.5 (was 0, same as neutral).
- Jobs, foreign: good -> mixed. B2: no independent link of the listed kinds (Rahu "related" no longer counts).
- Amitabh, career: mixed -> needs patience. B1: his Raj Yoga combinations are formed but not sound (0.5, was 1.0).
- Amitabh, business: mixed -> needs patience. B6 consistency: an exalted but combust planet (Mercury) now scores 0 like an own-sign combust planet (the old code checked exaltation before combustion and scored it +1).
- Amitabh, wealth: good -> mixed. B3: Dhana Yoga formed only by the 2nd/11th lords counts 0.5.
- Amitabh, education: good -> mixed. Same Mercury fix as business.
- Test 17, wealth: good -> mixed. A4, same pattern as Jobs.
- Test 25, health: strong -> good. B7: a harsh planet in the Lagna without a benefic aspect (-0.5).
- Test 33, business: mixed -> good. B5: the Lagna lord sits in a house of trade and initiative (+0.5).
- Test 33, children: good -> mixed. B6: Jupiter in an enemy's sign.
Raj Yoga (B1): still 1.0 in 7 of 8 charts (Amitabh 0.5); 3 of the 7 qualify only through a Mahapurusha yoga, so 5 of 8 without them.

## Fixes before Phase 4 (fix 1-6, 28 Nov 2026)
| Set | Answers/chart | Words per answer (avg / min / max) | Repeated sentences | Age-inappropriate | Wrongly removed | Unreconciled |
|---|---|---|---|---|---|---|
| all 8 | 46, 46, 46, 46, 54, 54, 50, 49 | 15.8 / 1 / 65 | 54.6% | 0 | 0 | 0 |

Repeated sentences rose from ~42-46% to 54.6% because the new aspect sentences ("Jupiter's aspect, strong by sign,
...") repeat across charts; Phase 4 replaces this text. Headline labels that changed (old -> new), mostly upward
because benefic and Lagna-lord aspects now count (fix 6):
Diana property good->strong, education mixed->good; Obama business mixed->good, wealth good->mixed, foreign
good->strong; Jobs wealth mixed->good (fix 3: his mildly negative 2nd house is no longer capped); Amitabh career
care->mixed, business care->mixed, wealth mixed->good; Test 17 marriage mixed->good, wealth mixed->good, children
care->mixed; Test 25 property mixed->good; Test 33 career mixed->good; Test 45 wealth mixed->good, health
good->strong. Full list with factors: owner-private/review/fixes-judgements.md.

## Phase 4 (paragraphs, 28 Nov 2026)
Measured on the long paragraph (`para`), which the PDF prints; the free page keeps the short answer.
| Set | Answers/chart | Words per answer (avg / min / max) | Repeated sentences | Age-inappropriate | Wrongly removed | Unreconciled | PDF build (s, en) |
|---|---|---|---|---|---|---|---|
| all 8 | 46, 46, 46, 46, 54, 54, 50, 49 | **139.4 / 118 / 150** | **2.5%** | 0 | 0 | 0 | 20.2-30.4 |

Checked by `CompositionTests`: 80-150 words in every answer, < 10% repeated sentences across the 8 charts, no cited
reason pointing the wrong way, at most one technical term per sentence and always explained, Hindi for every
fragment and no English left in Hindi paragraphs, banned words absent, every remedy disclaims a guarantee.

## Phase 5 (new questions and sections, 29 Nov 2026)
| Set | Answers/chart | Words per answer (avg / min / max) | Repeated sentences | Age-inappropriate | Wrongly removed | Unreconciled | PDF build (s) |
|---|---|---|---|---|---|---|---|
| all 8 | 46, 46, 46, 46, 59, 59, 51, 53 | 139.3 / 118 / 150 | 2.7% | 0 | 0 | 0 | en 24-30, hi 41-48 |

New answers (young natives only, by life stage): love or arranged, the partner's work, the direction, job timing,
government exam years. New PDF chapters: Your Top 10 Answers (chapter 1), Your Time Right Now and the Next 12
Months, Your Past, Your Personal Remedies. Hindi PDF build time was 110-130 s after Phase 4 and is 41-48 s after the
fast Hindi wrapper (`core/pdf/fastwrap.py`).
