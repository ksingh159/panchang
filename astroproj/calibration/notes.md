# Calibration notes (logged, not tuned)

Logged during the Phase 3 review (28 Nov 2026). These are observations to test in Phase 6. Nothing was changed to
make them come out right.

## Steve Jobs (b. 24 Feb 1955, 19:15 PST, San Francisco)
- Before the review fixes: career "mixed" (D10 weakens it) and job-vs-business "a job suits you better as the main
  path" for one of the best-known entrepreneurs.
- After B4 (Saturn rules both the 6th and the 7th for his Leo Lagna, so its strength is now split 50/50) and B5
  (Lagna/10th lord placement): job-vs-business reads "both paths are open". Career is still "mixed" because of D10.
- Lagna at Leo 29°06′: the Lagna sign changes with a +5 minute birth-time error, so confidence is low throughout.
  Recheck once the calibration set exists; do not adjust weights for this chart.

## Amitabh Bachchan (b. 11 Oct 1942, 16:00, Prayagraj; war time UTC+6:30 applied)
- Career "mixed" in the first export, "needs patience" after the review fixes (10th house under strain, 10th lord
  weak; his Raj Yoga combinations are formed but not sound under the stricter B1 rule, so 0.5 instead of 1.0).
- He has had an exceptional and lasting career. His birth time is disputed between sources and his Lagna is near a
  sign edge. This is the clearest known mismatch so far; log it, do not tune for it.

## Princess Diana (b. 1 Jul 1961, 19:45 BST, Sandringham)
- Marriage "mixed": the 7th house is strongly supported but the Navamsha (D9) weakens it, and harsh planets sit next
  to the Upapada. This is consistent with her actual marriage. Record it as a match, **not as proof**.

## General
- With the stricter B1 rule, a full Raj Yoga still counts in 7 of 8 sample charts (5 of 8 without Mahapurusha yogas).
  Phase 6 should check whether the factor separates charts at all on a larger set.
- Plain debility and an enemy sign both score -0.5 in the planet-strength table (see weights.json). Flagged for
  review.

## Phase 6 (29 Nov 2026)
- Amitabh Bachchan's time is rated **DD** on astrotheme (15:00 given there), while the sample reports use 16:00
  (war time UTC+6:30 applied). He was therefore left out of the calibration set. The clearest "mismatch" logged above
  is on a chart whose birth time is not reliable.
- Diana, Obama and Jobs are in the set (A, AA, AA); none of their results was used to set anything.
- Results: see docs/calibration-results.md. No weight changed.
