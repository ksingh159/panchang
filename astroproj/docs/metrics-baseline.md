# Report metrics — baseline and progress

Measured with `python scripts/report_metrics.py --pdf-time` on the four sample natives (Princess Diana, Barack
Obama, Steve Jobs, Amitabh Bachchan), English, report date 28 Nov 2026. Targets are the acceptance criteria in
`docs/engine-upgrade-plan.md`.

| Phase | Answers/chart | Words per answer (avg / min / max) | Repeated sentences | Age-inappropriate windows | Unreconciled contradictions | PDF build (s, en) |
|---|---|---|---|---|---|---|
| Target | — | 80–150 avg | < 10% | 0 | 0 | well under 120 |
| Baseline (Phase 1, commit after `8ebe6f5`) | 51 | 14.9 / 1 / 44 | 47.2% | 34 | 3 | 16.7, 15.9, 20.3, 19.2 |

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
