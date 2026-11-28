# Decisions log (unattended run, 28-29 Nov 2026)

Choices made without asking, during the fixes and Phases 4-6. Each says what was chosen and why, so any of them can
be reversed quickly.

## Fixes before Phase 4

1. **Friend's sign + combust = 0.** The brief gives exalted+combust +0.5, own+combust 0, neutral+combust -0.5 and
   enemy+combust -0.75 but not friend+combust. A friend's sign (+0.5) sits between own (+1) and neutral (0), so its
   combust value is put between theirs (0 and -0.5): 0. Moolatrikona + combust = 0, same as own sign.
2. **Cancelled debility + combust = -0.5.** Not in the brief. Neecha Bhanga alone is 0; combustion still dims, so
   the same -0.5 step as a neutral sign. Plain debility with or without combustion stays -1.0 (brief).
3. **Mercury's half penalty** is applied to the difference between the combust value and the plain sign value:
   Mercury exalted+combust = 1.0 + 0.5 x (0.5 - 1.0) = 0.75; enemy+combust = -0.5 + 0.5 x (-0.25) = -0.625. Stored
   as `mercury_combust_share` in weights.json.
4. **Raj Yoga soundness** (B1 rule) keeps its old meaning with the new states: a combust planet is still "sound"
   when it is exalted, moolatrikona or in its own sign; any other combust planet, and plain debility, is not.
5. **Mahapurusha factor** (weight 0.4) is added to the career topic only, the one topic where raj_yoga lived.
   A Mahapurusha yoga weakened by combustion ("mixed" in kundali_yogas) counts 0.5.
6. **A4 mirror cap** (fix 3): the "birth chart negative, varga supportive" sentence is now written only when the cap
   applies (normalised house value -0.5 or lower). A mildly negative house with a supportive varga gets neither the
   cap nor the sentence, because "the birth chart shows strain" would overstate a mild lean.
7. **"Steady" stability** (fix 4) has its own label and the shape text then names only the promise
   ("moderate promise"), so the text makes no comment on the path.
8. **Time-sensitive half weight** (fix 5): when the Lagna sign flips within +/-5 minutes, every factor that depends
   on the Lagna (houses, house lords, yogas counted from the Lagna, Mangal Dosha) counts at half weight; factors read
   from a planet's own sign (Venus, Jupiter, Sun, Saturn, Mercury, Mars, Moon as karakas) keep full weight. A varga
   factor that flips counts half. A factor hit by both is halved once, not quartered. Confidence is still lowered as
   before, so a time-sensitive chart gets both effects.
9. **Benefic and Lagna-lord aspects** (fix 6): +1 for an aspect from Jupiter, Venus, Mercury, a waxing Moon or the
   Lagna lord; +2 when that planet is exalted or in its own sign; 0 when it is debilitated. The Lagna lord's aspect
   is always protective, so a Saturn or Mars Lagna lord is no longer also counted as a harsh aspect. Amitabh
   Bachchan's 10th: exalted Jupiter (+2) and the Lagna lord Saturn (+1) now count; the house value moved from
   -0.75 to -0.25 (the 10th lord Mars is still in the 8th, in an enemy's sign and combust).
