# Janma Kundali engine upgrade — plan

Status: **plan only, nothing implemented.** Written 28 Nov 2026 for review before any code changes.

---

## 1. Current architecture (what exists today)

The calculation layer is correct and stays untouched (Swiss Ephemeris, true Lahiri ayanamsa with nutation, true node,
whole-sign houses, JHora "Traditional Parasara" vargas, Uma-Shambhu D2, local mean time before standard time).

| Layer | File | What it does today |
|---|---|---|
| Birth time | `core/utils/geo.py` → `localize_birth()` | IANA zone, or local mean time before 1906 (India) / LMT zones |
| Positions | `core/kundali_calculator.py` | D1 planets, Lagna, vargas (`core/utils/varga.py`), Vimshottari dashas; saved on `Kundali` |
| PDF positions | `core/pdf/kundali_report.py` → `collect()` | Re-derives speeds/retrograde, transits, dashas (DB), doshas, yogas into one `data` dict |
| Houses | `core/utils/kundali_houses.py` → `houses()` | Per house: lord placement, occupants, aspects, karaka, varga check (+ the varga's own house lord); integer `score` → verdict strong/good/mixed/care |
| Yogas | `core/utils/kundali_yogas.py` | `find_yogas()`, `planet_strength()` (dignity, combustion, retrograde), `overview()` |
| Doshas | `core/utils/dosha_remedies.py` | `mangal_dosha()` with parihara, `individual_doshas()` (joinings with orb grading), remedies |
| Customer answers | `core/utils/life_questions.py` | `Reading` (facts helpers + dasha `periods()` + double transit) and one function per topic that **computes the verdict and writes the English/Hindi strings in the same place** (~45 Q&As) |
| PDF | `core/pdf/kundali_report.py` `build()` + `core/pdf/book.py` | Ch.1 birth, 2 You at a Glance, 3 Your Questions Answered, 4–11 technical, 12 notes; watermark/encryption in `book.protect()` |
| Page | `core/view_kundali.py` `chart_yogas_doshas()` + `templates/kundali/detail.html` | Short answers with a "Technical details" expander |
| Tests | `core/tests.py` (186 tests) | Includes `LifeQuestionsTests`, `KundaliYogaTests`, `ParashariVargaTests`, `HistoricalTimeD24AndNeechaBhangaTests` |

### How one answer is built today
`life_questions.marriage(r)`: reads `r.hscore(7)`, karaka strengths, delay/early indicators → sums into `score` →
`level(score)` gives a word ("good support") → an f-string per question. Verdicts are independent per topic (no
cross-checks), varga only enters through the house score, timing is `periods()` with no age filter beyond a
`min_age`, and every chart gets the same sentence for the same branch.

### Why the review findings happen (root causes)
| Finding | Root cause in the code |
|---|---|
| One-line answers, jargon | Each answer is a single f-string built around `level()` words |
| Age-blind windows (Amitabh 84 → "first marriage period 2026") | `periods()` only has `min_age`; no life-stage model; summary still says "First supportive period" |
| Contradictions (Jobs job vs business; Diana 7th strong vs D9 weak) | Topics scored separately; varga text printed but its score is diluted in the house total |
| Repeated stock sentences | One fixed sentence per branch, no variants |
| Missing questions | Not implemented |
| Only forward-looking | `periods()` drops everything before "now" |

---

## 2. Target design

### 2.1 Facts layer — `core/interpret/facts.py`
Promote `Reading` into a plain data object built once per chart:

```python
@dataclass
class ChartFacts:
    signs, lons, asc, asc_lon, retro              # D1
    houses: list[HouseFact]                       # from kundali_houses, plus raw parts (lord_score, occupant_score, varga_score ...)
    planets: dict[str, PlanetFact]                # dignity, combust, retro, house, functional nature for this Lagna
    yogas, doshas, mangal
    vargas: dict[int, VargaCheck]                 # +1 / 0 / -1 per (house, varga) incl. the varga's own house lord
    dashas: list[DashaWindow]                     # MD/AD/PD with start/end, age_at_start, age_at_end, past/current/future
    transits: TransitTable                        # monthly Jupiter/Saturn/Rahu-Ketu/Mars signs for 24 months
    age: float; life_stage: str; report_date
    profile: NativeProfile | None                 # optional marital status, children, occupation (Phase 2, needs approval)
```
`kundali_houses.houses()` gets a small change: also return the components of its score, so the judgement layer can
weight them instead of re-deriving.

### 2.2 Judgement layer — `core/interpret/judge.py` + `core/interpret/config/weights.json`
- One `Judgement` per topic: `score` (float, clamped −3…+3), `confidence` (low/medium/high from agreement of
  factors and birth-time sensitivity), `factors` (ranked list of `(factor_key, weight, sign, facts)`), `timing`
  (windows already filtered by life stage).
- Every weight in `weights.json` (JSON, because PyYAML is not installed and we add no dependencies), e.g.
  `{"marriage": {"house7_lord_dignity": 1.0, "venus_dignity": 0.8, "d9_7th_check": 1.2, "upapada_2nd_malefic": -0.5, ...}}`.
- **Varga adjusts the headline:** the D9/D10/D7… check is its own weighted factor (not buried in the house score), and
  a −1 varga caps the headline at "mixed" unless D1 is very strong (rule in config).
- **Reconciliation** — `core/interpret/reconcile.py`: pairs (job vs business, career vs wealth, marriage vs
  Upapada/D9, children vs 5th/D7, property vs wealth). When two judgements disagree by more than a configured
  margin, one combined verdict plus a generated "because X; but Y" sentence; never two flat ratings side by side.
- Confidence also drops when the birth-time margin flips a factor (Lagna near a sign edge, D9/D60 sensitivity).

### 2.3 Narrative layer — `core/interpret/compose.py` + `core/interpret/templates/<topic>.json`
- Each answer = ordered slots: **direct answer → main reason (plain words) → daily-life meaning → what's in your
  favour → timing → what to do (practical + traditional remedy)**, target 80–150 words.
- Fragment library keyed by factor (`7th_lord_in_8th`, `venus_debilitated`, `rahu_in_7th`, `d9_confirms_7th` …),
  **3–4 variants each, English and Hindi side by side** (the site is bilingual; Hindi must come from the same
  judgement, as today).
- Deterministic variant choice: `hash(chart_fingerprint, question_key, fragment_key) % n_variants`.
- Plain-language rules enforced by tests: at most one technical term per sentence (a glossary decides what counts as
  technical, explained on first use), ages given with dates for natives under 40.
- Templates are versioned JSON you can review; no LLM at report time.
- "Why the chart says this" and "Basis" stay, rendered smaller after the paragraph.

### 2.4 Life stages — `core/interpret/config/life_stages.json`
`<18, 18–35, 35–50, 50–65, 65+`; per topic, which question branch applies (marriage → first marriage 18–40, harmony
40+; education → studies <30, learning/teaching later; children → having children 22–42, children's welfare later;
career → job/promotion, then legacy 65+). Windows outside the stage are dropped or reworded; no first-marriage window
after ~45 unless the profile says unmarried.

---

## 3. Phases

| # | Deliverable | Files | Tests / metric |
|---|---|---|---|
| 1 | Golden calculation tests for Diana, Obama, Jobs, Amitabh (positions to 1″, Lagna, nakshatra/pada, dasha starts, varga signs); `scripts/report_metrics.py`; baseline numbers recorded | `core/tests.py` (new `GoldenChartTests`), `scripts/report_metrics.py`, `docs/metrics-baseline.md` | Diana values from the brief checked first; if any differs by >1″ I stop and report before going on |
| 2 | Age / life-stage gate; optional profile inputs | `core/interpret/facts.py`, `config/life_stages.json`; **model + form change needs your approval** (see §5) | 0 age-inappropriate windows on the four samples |
| 3 | Judgement + reconciliation, weights in JSON | `core/interpret/judge.py`, `reconcile.py`, `config/weights.json`; `life_questions.py` becomes a thin adapter | Jobs: one job/business verdict; Diana: marriage headline lowered by D9; 0 unreconciled pairs |
| 4 | Composer + template library (marriage, career, wealth first, then the rest), both languages | `core/interpret/compose.py`, `templates/*.json`, PDF chapter 3 rendering | avg 80–150 words; <10% repeated sentences across charts; one-term-per-sentence test |
| 5 | New questions and sections: love vs arranged, spouse profession/appearance/direction, job timing, government-exam years, best months; "Your time right now"; 12-month forecast; personal remedies page; "Your past, read from the chart"; "Your Top 10 Answers" front page | new topic modules + templates; PDF chapters | unit tests per section; sections appear in the PDF with branding/watermark intact |
| 6 | Calibration harness | `calibration/charts.json` (birth data, Rodden rating, dated events), `calibration/run.py`, `docs/calibration-results.md` | hit rate vs random baseline per topic, reported honestly |

After each phase: full test suite, `report_metrics` on the four samples, before/after numbers in the summary.

### Classical basis for the new sections (to be checked before use)
- Functional benefics/malefics per Lagna (gemstone rule): BPHS chapter on functional natures — verify chapter
  number in the edition we cite before printing it.
- Transit results from the Moon (12-month forecast): Phaladeepika's Gochara chapter — verify chapter before citing.
- Gemstones, rudraksha, colours, numbers: these are **tradition**, not BPHS; they will be labelled "traditional"
  with the existing rule of only citing what is verified.

---

## 4. Risks

1. **Volume of reviewed text.** ~45 existing + ~20 new questions, 6 slots each, 3–4 variants, two languages:
   roughly 1,500–2,500 template strings. I can write them, but they need your / an acharya's review before sale.
   Proposal: ship marriage, career, wealth first (Phase 4a), review, then the rest.
2. **Hindi parity.** Every fragment needs a Hindi variant; the existing "no English left in Hindi" test is extended to
   templates.
3. **Calibration honesty.** Four famous charts prove nothing statistically; with 50–100 AA/A charts the harness can
   show a hit rate vs random baseline. Results may be near baseline; the report will say so and weights will not be
   tuned to famous charts.
4. **Birth-time sensitivity.** Paragraphs that rely on D9/D10/D60 or a Lagna near a sign edge get lower confidence
   and softer wording.
5. **Longer PDFs.** Chapter 3 grows from ~8 pages to ~25; build time (now ~21 s) must stay well under the 120 s
   gunicorn timeout. Measured each phase.
6. **Sensitive topics.** Separation, second marriage, infertility, health, death: template tests forbid certain words
   and require constructive advice, extending today's safety rules.
7. **Uncommitted work.** The working copy already holds the kundali patch, two review rounds and the current customer
   answers — none committed. "Commit per phase" needs a decision on how to commit that first (§5).

---

## 5. Decisions needed from you before Phase 1

1. **Commits.** The brief says commit per phase; earlier you asked me not to commit without approval. May I (a) first
   commit the current uncommitted kundali work as one baseline commit (excluding your logo and `book.py` changes),
   then (b) commit each phase locally without pushing, and you approve pushes/deploys?
2. **Data model / order form (Phase 2).** Add three optional fields to `Kundali` (`marital_status`, `has_children`,
   `occupation`) with a migration and three optional inputs on the create-kundali form? (The PDF purchase form stays
   unchanged.)
3. **Samples folder.** `samples/` with before/after PDFs would put ~25 MB of famous people's charts into git. Keep them
   in `owner-private/samples/` (git-ignored) instead, with `CHANGELOG.md` in the repo?
4. **Config format.** JSON for `weights.json` and the template library (no new dependency), OK?
5. **Order of Phase 4 topics.** Marriage → career → wealth → the rest, with a review stop after the first three?
6. **Page vs PDF.** The new long paragraphs, past reading, 12-month forecast and remedies go only in the paid PDF; the
   free page keeps the short answers (as you decided earlier). Confirm.
