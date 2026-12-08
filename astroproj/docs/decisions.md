## Summary: unattended run, 30 Nov 2026

- **Four 500s fixed:** `72a7bd4` (`/my-kundalis/<id>/`, `/settings/`, `/eclipses/<id>/` when signed in, and
  `/auspicious-yogas/stats/`, which was removed). Full suite passed first (263 tests); nothing to re-fix.
- **Dev database migrated:** `core.0023_kundali_profile` applied. Nothing is pending now. Backup taken first:
  `D:\Fyers API\db-backups\db.sqlite3.pre-0023-2026-11-30.bak`, outside the repository.
- **Branded 404 and 500 pages:** `d9498cf`. Each was rendered once with DEBUG=False: the 404 shows the full
  layout, and the 500 makes 0 database queries.
- **`docs/deploy-checklist.md`:** backup, pull/push, migrate (0023), collectstatic, restart, live checks, rollback
  order. Committed with this summary in the commit after `d9498cf`.
- **Earlier commits not yet deployed:** rebrand `4f9236e`, contrast fixes `4177d49`. Nothing was pushed or
  deployed.
- **Decisions:** 54-64 below. Later the same day: brand v2 logos, saffron "Get Panchang" and the one city
  rule (decisions 65-70).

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

## Phase 4 (paragraphs)

10. **Short answer stays, paragraph is added.** Every answer keeps its short `a` (the free page) and gets `para`
    (the PDF). No existing short answer was rewritten, so the page and its tests are unchanged.
11. **Question ids and states come from the engine.** Each topic function tags its answers with `qid`, the `state`
    it decided (yes/no, label, window, branch) and the facts behind it (`life_questions._tag`). The composer never
    re-derives a verdict, so the paragraph cannot disagree with the short answer.
12. **Where the variants live.** Variants (3-4 each) are on the shared frames (direct answer, reason, favour, timing,
    remedy), the promise and path phrases and the topic consequences. The per-question cores (what is answered and
    the practical step) are one reviewed line per question and state; the variety comes from the frames around
    them. Writing 3-4 versions of ~150 cores in two languages would have tripled the text for review without
    changing what is said.
13. **Five sentences, not six.** "Direct answer" and "main reason" share the first sentence ("...; mainly because
    ..."), and "timing" and "what to do" share the fourth. This keeps the order the brief asks for, keeps paragraphs
    within 80-150 words, and puts a chart-specific fact (a planet, a house, a date) in every sentence, which is what
    brought cross-chart repetition from 17% to 2.5%.
14. **"When" questions** cite the dasha behind the window as their reason (not a strength or weakness factor), and
    the timing slot then gives the second window or says none follows.
15. **One technical term per sentence:** a list of yoga names is shown as the first name plus "along with N other
    helpful combinations"; doshas likewise. "Lagna lord" is written "the ruler of your rising sign"; dignities are in
    plain words ("at its strongest by sign"); D-numbers are not printed in paragraphs.
16. **Over 150 words:** the "in your favour" sentence is dropped first, then the remedy uses a compact frame; the
    same slots are dropped in Hindi so both languages say the same thing.
17. **Remedy planet:** the planet behind the weakest factor cited for that question (the house lord for a house
    factor); if nothing is weak, the planet behind the main reason. Gemstones are never in paragraphs.
18. **Health** uses its own vitality frames and never the word "promise"; the "banned words" test also forbids
    "divorce", "death", "lifespan", "diagnosis", disease names and "infertile/childless" anywhere in paragraphs.

## Phase 5 (new sections)

19. **Love vs arranged** (tradition, no single verse): love points for a 5th-7th lord link or exchange of houses,
    Venus with Mars or the Moon, Rahu in the 5th or 7th; arranged points for the 7th lord with the 2nd/9th lords,
    Jupiter or Saturn touching the 7th. A lead of 2 points decides; otherwise "both are open". Asked only when the
    branch is first marriage or companionship (not for a married profile).
20. **Partner's work** from the 4th house (the 10th counted from the 7th) and its lord, using the existing career
    field table. **Direction** from the 7th sign's element (fire east, earth south, air west, water north) and the
    7th lord's traditional direction; the text says to read it lightly.
21. **Job timing** uses the 10th and 6th lords (with planets in the 10th, Saturn, Mercury) through the same
    life-stage gate as the career windows; not asked at the legacy stage.
22. **Government exam years**: years where the sub-period lord is the Sun, the 10th lord, the 6th lord or Jupiter for
    at least 6 months, or 3 months with Jupiter transiting a kendra or trikona from the Lagna. Only ages 18-35
    (common Indian exam age limits, with relaxations), only when age <= 33 or the profile says student/looking.
    A year that is mostly over on the report date (from September) is not offered.
23. **12-month forecast**: Gochara from the Moon sign (good houses as commonly taught; weights Jupiter/Saturn 2,
    Rahu/Mars 1, Sun/Venus/Mercury 0.5; an unfavourable house counts minus half the weight) plus the month's
    sub-period lord strength. Focus of each month = the house the Sun transits from the Lagna. No Phaladeepika
    chapter is cited because the edition was not re-checked here (the plan asked to verify before citing).
24. **Gemstones** only for the Lagna lord, a yogakaraka, and 5th/9th lords that do not also rule the 6th, 8th or 12th,
    are not debilitated and not in a dusthana. Rahu and Ketu never get a stone. Blue Sapphire carries an extra
    trial-period caution; every stone sits under a "consult a qualified astrologer before wearing" box.
25. **Rudraksha left out**: the mukhi-to-planet mapping differs between sources and could not be verified offline.
26. **Planets to support** on the remedies page are the three planets most often chosen as the remedy planet in the
    answer paragraphs, with their beej mantra, day, colour and charity (tradition).
27. **Your past** lists every sub-period since age 15 with the areas its planet rules and occupies and a tone from
    the planet's strength; it is phrased as "likely" and invites the reader to check it against their life.
28. **Top 10** front page: a priority list by age (under 40: marriage, career, exams, money, studies; 40+: the
    current period, legacy, money, health, married life, children), first sentence of each paragraph without the
    "In short," opener. It is chapter 1, so every later chapter number moved by one (the free page is unchanged).
29. **Free page**: keeps the short answers and adds one teaser line per topic (count of answers and the remedy
    planet). Paragraphs, forecast, past, remedies and Top 10 are only in the PDF.
30. **Hindi PDF speed**: with the long paragraphs a Hindi PDF took 110-130 s (fpdf2's line breaking re-shapes the
    whole line with HarfBuzz after every character). New `core/pdf/fastwrap.py` wraps Hindi text by cached word
    widths and draws one cell per line, in the Devanagari font itself (with the Latin font first, a line starting
    with digits drew them with the wrong font's glyphs). Hindi now builds in ~40-50 s. Hindi paragraphs are
    left-aligned instead of justified. `book.py` was not changed (it holds the owner's uncommitted edits).

## Phase 6 (calibration)

31. **Source.** AstroDatabank shows a browser-check page to automated readers, so it was not retried. Birth data
    and Rodden ratings come from astrotheme.com (it republishes the Rodden rating and time source); events from the
    English Wikipedia article. Both URLs are stored per chart.
32. **Only AA and A**: 72 candidates checked, 42 kept (18 Indian, 24 others; 23 AA, 19 A). Half Indian was not
    reachable: many well-known Indian times are B, C or DD (including Amitabh Bachchan, DD, 15:00 vs 16:00 in the
    sample report), or have no time.
33. **Event rules**: year-only dates dropped; month-only dates scored on the 15th; deaths kept only to end the life
    span, never scored (the report never predicts death). Events extracted from article summaries are flagged in
    `events_note` per chart.
34. **What counts as a hit**: the harness tests the report's own timing rule over the whole life (every Antardasha),
    not just the 2-3 windows the report prints, so the coverage is known and the random baseline is exact.
    "Difficult" periods for setbacks are defined in `calibration/run.py` (6th/8th/12th lords or weak planets there,
    linked to the topic); the report itself has no such list except the health "extra care" windows.
35. **No weight changed.** No factor failed clearly across many charts; the weakest result (marriage timing, 7 of
    30 against an expected 10) has p = 0.18 for doing that much worse than chance. Weights stay "provisional".
36. **Bug found by the test**: `coverage()` double-counted overlapping windows. Antardashas never overlap, so the
    published numbers were unaffected (tables regenerated and identical); fixed anyway.
37. **Held-out split** (29 Nov 2026): 15 of the 42 charts moved to `calibration/holdout.json`, stratified by
    Indian/other and AA/A, seed 20261129 (details in `calibration/README.md`). The other 27 are the dev set. Tune on
    dev only; run `--set holdout` once to confirm. A test stops anything else from reading the held-out file. Nothing
    was tuned when the split was made.

## Final PDF review (29 Nov 2026: sonia.pdf, young25.pdf)

38. **Place of birth.** `scripts/sample_reports.py` passed the name as the place; it now takes the place from
    `sample_natives.PLACES` (or the calibration chart). The order flow was already right (tested through the form);
    the PDF also prints coordinates instead of a place that is blank or equal to the name.
39. **Windows are single sub-periods.** `Reading.periods` no longer merges consecutive Antardashas into 5-7 year
    spans. Eligibility is unchanged; each topic prints its best Antardasha and one backup at most, ranked by the
    Antardasha lord's points, both lords' points, a start within 12 years, a link to the topic's house, then (tie-break
    only) how many topics already use it, strength and earliness. The calibration harness tests eligibility over the
    whole life, so its numbers are unaffected. At 79 only two sub-periods start before age 85, so several topics still
    share one window; the opening then says so plainly.
40. **Top 10:** no window in more than two answers (the next-best window is used, or the answer is left out). A health
    "extra care" window that is another topic's best window gets a reconciling sentence.
41. **Topic structure.** Each topic opens with its shape (promise + path), main window (+ backup) and one remedy;
    each question then gives its direct answer, its own reason as a separate sentence and one tip (25-89 words, 96%
    within 40-90). No reason or frame is repeated inside a topic. "Smooth" is capped at "steady" when an answer of the
    topic reports friction (marriage also: harsh planet on the 7th, Upapada strain or a weak Navamsha).
42. **Repetition across charts** (owner's decision, 29 Nov 2026): at most 15% of all answer sentences may recur
    across the 8 sample charts, at most 11% of reason and opening sentences. Direct answers have 6 frame variants
    plus one chart fact (the house the answer is read from, its meaning and ruler); tips have 6 frames, each with a
    chart fact (the running period and its end, the age now, or the house's ruler), chosen by chart hash. The tip
    lines themselves are unchanged. A tip that already points to a time ("then", "those years") gets no period fact.
    Figures then: 9.5% of answer sentences, 9.1% of reason/opening sentences; answers 40-90 words.
43. **Age gate:** from 60 with no marital status, marriage reads as family harmony and companionship (no "supports
    marriage" window, no chart matching); children as children's and grandchildren's progress unless the customer
    said none; competitive exams dropped. From 70, business reads as managing what you have built. Top 10 for 65+
    leads with the current period, health, family, legacy, wealth and property.
44. **Plain words:** forecast tips name the area, not the house number; the intro states that the verdict is
    Moon-sign gochara + the running sub-period and the spotlight is the Sun's house from the Lagna. "You at a Glance"
    names the factor that fired. One format in the past section ("X period, Y sub-period", "age 67" not "67-67").
    Mangal Dosha says which point it is counted from. "Make the most of" for good windows; small counts in words.
45. **Appearance wording** (owner's rule, 29 Nov 2026): appearance text describes only height, build and frame, face,
    complexion, eyes and hair, never an intimate part of the body, even where a classical text does. All 12 Lagna
    descriptions now name the face explicitly ("a round face with soft features", Hindi "गोल चेहरा, कोमल नैन-नक्श").
    `compose.appearance_ok()` holds the banned words (English and Hindi); the planned "Physical Build and
    Appearance" section must pass it too.
46. **Repetition inside one report** (v2 PDF review, 29 Nov 2026): frames are chosen by hash of (chart, question,
    slot) and counted per report: any one frame, and any two-word-plus opener ("In short", "Going by the chart") or
    every "Yes ..."/"Not ..." opener together, at most 3 times; the age fact at most twice. When a slot's variants
    are used up the sentence simply starts with the answer, the reason or the tip. "Here is the answer" / "The direct
    answer" / "उत्तर यह है" are gone. Variant pools grew (10 direct per family, 18 detail clauses, ~20 tip frames on
    the question's own house and ruler) so the caps do not push sentences back to bare, repeated lines. Figures then:
    10.0% of answer sentences recur across the 8 sample charts, 8.5% of reason/opening sentences; answers 40-90.
47. **Tips by age:** questions carry a `do_60` tip (upkeep, paperwork and passing on property; safe savings; no
    training, raise, employer or down payment). The "fits this stage of life" frame is used only on those.
48. **The promise names the real weakness:** when the house ruler is weak by sign (enemy, debilitated, combust) the
    opening names the sign ("held back by Venus in Cancer, an unfriendly sign for it"); a 6th/8th/12th placement is
    named as the house; otherwise the neutral "With Venus ruling your 7th house" wording.
49. **House names:** "your 7th house of marriage and partnership" / "विवाह और साझेदारी के सप्तम भाव" once per topic,
    then "your 7th house" / "सप्तम भाव". An answer that falls under 40 words after shortening gets one plain fact
    about its house.
50. **Hindi:** "समर्थन" replaced by natural forms (अनुकूल, अनुकूलता, के योग; 0 left in the report); yoga status
    translated (पूर्ण, आंशिक ...); Scorpio "निजी" -> "अंतर्मुखी"; cover label "प्रस्तुत:" above the name. A test builds
    the Hindi PDF and checks every drawn string: English is allowed only for the customer's own details, the time
    zone, the bilingual planet headings ("चन्द्र · Moon") and the quoted Jagannatha Hora option 'Traditional Parasara'.
51. **One strength scale** (release fix, 29 Nov 2026): `kundali_yogas.dignity_state()` is the only planet-strength
    state (dignity incl. friend/neutral/enemy, moolatrikona, cancelled debility, combustion); the judgement layer
    and every printed strength use it, with the word from the judgement value: strong +1, good +0.5, average 0,
    weakened -0.5, weak -1 ("Venus: weakened (in an enemy's sign, Cancer)"). The "Why" bullets, the yoga
    chapter's strength notes and the planet table's dignity column all print it. The yoga formation rules keep
    their legacy labels internally so no yoga verdict changes. A test checks the printed word against the
    judgement layer for 9 charts in English and Hindi.
52. **Window order:** the nearer of the two windows comes first, unless the later one is clearly stronger (its own
    lord, or the two lords together, score higher); then the opening says "the strongest window is later, in
    <years>; a nearer one comes in <years>".
53. Joiners "the plain step for your Nth house" and "as your Nth house, under <planet>, shows" removed.

## Route fixes, error pages and deploy notes (unattended, 30 Nov 2026)

54. **Step 1 was already done.** The full suite had passed (263 tests) and the four fixes were committed as
    `72a7bd4` before this run started, so nothing was re-run or re-committed.
55. **Backup before migrating the dev database.** `db.sqlite3` was copied before `migrate`. `.gitignore` does not
    cover a `.bak` file in the project, so the copy was moved to `D:\Fyers API\db-backups\`, outside the
    repository, where it cannot be committed by accident.
56. **`/my-kundalis/<id>/` redirects** to `/kundali/<id>/` after a 404-unless-owner check. Rendering the kundali
    page at a second address would give one page two URLs. `/kundali/<id>/` already refuses other users.
57. **`/auspicious-yogas/stats/` removed, not built.** It showed raw database counts of yoga combinations, had no
    template, no links and no sitemap entry, and returned 500 on the live site. It reads as a leftover developer
    page. A test pins it as 404.
58. **`/settings/` PUT fixed with GET.** It wrote fields that were renamed (`current_*` → `city`, `latitude`,
    `longitude`, `timezone` in migration 0010) or never existed (`notify_*`, `date_format`, `kundali_style` ...).
    It now writes only real fields: location, `language`, `calculation_method`, `month_system`. Not fixed, as
    outside the four routes: `/settings/sync/` still reads non-existent sync fields, `Eclipse.save()` makes dates
    aware while `USE_TZ` is False (the database refuses them), and three unrouted panchang API functions still
    read `current_timezone`.
59. **404.html extends base.html.** Django renders 404s with the request context, so the full layout works: logo,
    cream top bar, maroon nav, footer. `noindex, follow`.
60. **500.html is self-contained, not `{% extends 'base.html' %}`.** Django renders it with no context (no context
    processors, user or CSP nonce). Base also reads the user, messages and includes. So the page repeats the
    layout's look using only `{% static %}` and `{% url %}`. It has no scripts, because they would need the
    nonce; inline styles are allowed (`style-src 'unsafe-inline'`). The site name is written out because
    `SITE_NAME` comes from a context processor. The nav carries only the three requested links, which wrap on a
    phone, so no hamburger menu is needed.
61. **Both error pages show English and Hindi together**, whatever the URL's language, as asked. A broken page
    should not depend on the language machinery.
62. **The DEBUG=False render check** ran `collectstatic` into a scratch folder through `override_settings`, so the
    project's `staticfiles/` was untouched. The local manifest predates the new icons, and hashed names fail
    without it. The 404 was requested over https with `SITE_URL` cleared, because DEBUG=False otherwise
    301-redirects to https and the canonical host. The 500 was rendered through Django's own `server_error` view
    with a query counter (0 queries).
63. **The deploy checklist is written for Railway**, which is what `railway.json` describes. Migrate (pre-deploy
    `release`) and collectstatic (build) already run on every deploy. The checklist still lists both, with the
    log line to look for and the command to run by hand. The backup uses `pg_dump` of `DATABASE_URL`, plus
    Railway's own backup button.
64. **Rollback order.** Migration 0023 adds three NOT NULL columns without a database default, so the older code
    could not create kundalis against them. The checklist says to run `migrate core 0022` before redeploying the
    previous code.

## Brand v2, panchang buttons and the one city rule (30 Nov 2026)

65. **v2 brand files copied byte for byte.** Their sizes are 558×80 and 280×76 for the @2x logos, as specified.
    The 1x logos are now 279×40 and 143×38, so the `width`/`height` attributes in base.html and 500.html were
    updated. The mobile @2x (280) is not exactly twice its 1x (143), so on 2x screens the mobile logo draws
    140 px wide instead of 143. The app icons, favicons, social avatar and elephant masters were identical to v1.
66. **"Get Panchang" label is #6E1522, not #8B1A2B.** On the saffron #EE8C30 background, the brand maroon
    #8B1A2B gives 3.7:1. That is under WCAG AA's 4.5:1 for 14 px bold text. #6E1522, a darker shade of the
    same maroon, gives 4.7:1. The background stays exactly #EE8C30. On hover the button turns maroon with white
    text (9.2:1). The style is scoped to the panchang date form; the shared `.btn-primary` is unchanged.
67. **One city rule** in `core/utils/user_city.py`, used by every page with times: a city picked on this
    request (and remembered in the session), else the signed-in user's profile city, else the visitor's last
    choice, else Varanasi. Before this there were three rules: the panchang page fell back to Mumbai, most
    other pages to New Delhi, and aaj ka panchang and choghadiya/hora ignored saved cities. A picked name the
    GeoNames table cannot find is also looked up in the site's own city list (`cities.py`).
68. **The profile city always counts as "saved".** The register form's own Mumbai option posts exactly the model
    default (Mumbai, 19.0760, 72.8777), so "never chose" cannot be told from "chose Mumbai". Email sign-ups
    must pick a city. New Google sign-ups, who never see a city form, now get the city they last chose as a
    visitor, else Varanasi, instead of the Mumbai model default. Existing Google accounts keep their stored
    city.
69. **Pages that name fixed cities keep them.** `/aaj-ka-panchang/` without a saved city stays the Varanasi +
    Delhi page, and its location box shows Varanasi. With a saved or picked city other than Varanasi it shows
    that city, with the city in the H1 and its own lede. City URLs such as `/aaj-ka-choghadiya/delhi/` and
    `/aaj-ka-panchang/mumbai/` show their URL's city, now also in the location box. Festival *dates* stay
    computed for Varanasi (Kashi rules) and the lede still says so; the location box and puja times are the
    visitor's city. These pages are not cached publicly (only the grahan globe JSON is, and it has no city), so
    a personalised default cannot leak between visitors. Unchanged: the JSON API `/panchang/anonymous/` keeps
    its New Delhi default for callers that send no coordinates.
70. **No full suite run (as asked).** 22 page test classes (92 tests), the new `CityRuleTests` and
    `CrashingPageTests` passed.
71. **Sample kundali PDF is a made-up "Demo Profile", not a famous person.** The young25 birth data from
    `scripts/sample_natives.py` (Lucknow, 2001), built by `scripts/build_public_sample.py` into
    `static/samples/kundali-report-sample(-hi).pdf`, the full 47/44-page report exactly as buyers get it, with
    the licence line "Sample report · free sample · SAMPLE". Real people's reports (Obama, Diana) were not used
    on a public page, because of the personal predictions in them. Rebuild and commit after changes to the
    report. Linked on Create Kundali (below the form) and on the home page's Kundali section, in the page's
    language with a link to the other one.
72. **Gochar login backdrop is the transit wheel.** Logged-out visitors sent from `/transits/` to login or
    register now see `static/landing/transit.webp` (the home page's wheel) blurred behind the form; links
    from kundali pages keep the blurred kundali teaser.
73. **Kundali report price doubled: ₹500 / $20** (was ₹250 / $10), owner's request 30 Nov. Set only in
    `core/utils/payments.py`; the Aahaar guide stays ₹100 / $5.
74. **Free kundali page now looks like the report and locks its chapters.** Owner: the free page gave away
    nearly everything the PDF sells and looked like "sticky notes on a wall". The page now has the report's
    cover (gold frame, serif "Janma Kundali", Lagna / Rashi / Nakshatra / birth month) and numbered chapters.
    Free: D1 chart, D1 planet table, 2 of the life answers, yoga/dosha names with a status pill, the 12 house
    verdicts, the running Mahadasha/Antardasha and the next Mahadasha, the running or next Sade Sati/Dhaiya,
    today's transits. Locked (shown as a lock card with the price): the other 16 vargas, the remaining
    answers, why each yoga forms / its strength / timing / remedies, the house readings, the full dasha
    timeline, the 100-year Shani table. Locked text is removed in the view (`view_kundali._free_view`), not
    hidden with CSS, and the chart JSON carries D1 only. Buyers of that kundali's report, and staff, see the
    full page. Tests: `FreeKundaliPageTests`.
75. **Free kundali page sells with the visitor's own chart (owner, 1 Dec).** Three additions, all on the free page
    only: (a) a "Your Top 10 Answers" chapter with the report's own ten questions (`interpret.sections.top10`);
    `FREE_TOP10` = 2 answers from the free topics are shown, the other answers are removed in
    `view_kundali._free_top10`, not hidden. (b) Each locked answer card shows its verdict pill (the house pills'
    words), the summary's first sentence and the confidence; a first sentence containing a digit is dropped so no
    date or age leaks (`_locked_question`). (c) "Look inside the report": four page thumbnails of the public
    sample (`static/samples/pages/{en,hi}-*.webp`, 360 px), each opening the sample PDF at that page, under the
    Top 10 and in the offer box. Re-render the thumbnails when the sample PDF is rebuilt (page numbers in
    `view_kundali.SAMPLE_PAGES`). Chapters after 01 renumbered. Tests: `FreeKundaliPageTests`.
\r\n76. **Kundali page, second pass (owner, 1 Dec).** The planet table follows the chart-type menu: D1 rows come from
    the server with a Lagna row and the nakshatra pada; a divisional chart rebuilds the rows (sign, degree, house)
    in the page script and hides nakshatra/pada, which are D1 values (`varga.position` keeps the natal nakshatra).
    The "Sun - D1 Chart" detail card is gone; clicking a planet in the chart highlights its row. Yogas/doshas and
    the twelve houses are tables on the free page and expandable rows (`details.kd-row`) for buyers, instead of
    card grids; the locked answers are rows too. The full-strength yoga pill reads "Strong" (was "Yoga"). Age
    ranges read "about age 35", never "35-35" (`life_questions._age_span`, `compose._window_text`).
\r\n77. **Readable timing windows (owner, 1 Dec).** The owner saw a best marriage period of three months (Dec 2026 -
    Feb 2027) and the same months again for children, and one window for both the career step and a job change.
    `Reading.periods` now ranks, ahead of the old order: a window with under `MIN_WINDOW_MONTHS` (6) left yields to
    a longer one; with `avoid` / `after` a related topic's window (marriage's for children, the career step's for a
    job change) or a children window before the marriage window (while still "if not yet married") yields to any
    other qualifying window; with `by_age` a first-marriage window after `MARRIAGE_USUAL_UNTIL` (34, or 4 years from
    now if later) yields to an earlier one. When children have no window but marriage's, they get its later part
    (from the first children-carrying Pratyantar in its second half; `_later_part`). The Top 10 prints a date range
    once (`MAX_WINDOW_USES` 2 -> 1). These only reorder qualifying windows; eligibility is unchanged.
    `scripts/window_audit.py` (150 made-up natives aged 20-45, report date 1 Dec 2026), before -> after:
    best windows under 6 months 162 -> 24 of 1462; children = marriage window 22 -> 2 of 123; job change = career
    step 48 -> 0 of 150; repeated Top 10 date ranges 78 -> 1; young (<32) unmarried with a first-marriage window
    after 36: 32 -> 9 of 68. `report_metrics.py`: unchanged except Top 10 reuse 2 -> 1; calibration dev set
    identical. Two page tests updated for decisions 74/75 (Technical details and the Top 10 on the free page).
\r\n78. **45 and single, divorced, with or without children (owner, 1 Dec).** Checked with the engine: single at 45 asks
    "When is marriage likely?" (window up to age 70); divorced asks about companionship or a new marriage; a child
    gives "your children's progress"; "no children" after 45 gives the family branch. Fixed: an unmarried native of
    `PACE_QUESTION_BELOW_AGE` (35) or more is no longer asked "Early, timely or delayed?" (it answered "at the usual
    age" at 45); the family branch (said no children) speaks of "the younger generation in your family", never
    "your children" (`questions.json` children.head @family, and its question); the Top 10 leaves out an answer
    whose window it has already printed instead of swapping in another window (it printed dates the full answer in
    chapter 4 did not give). Sample PDFs rebuilt (the studies answer left the Top 10 for that reason).
\r\n79. **Life details and the customer's own questions (owner, 1 Dec).** The owner: at ₹500 a reading must never
    contradict the life the customer told us about, and asking a single person about children "felt weird".
    The birth-details and checkout forms (`kundali/_profile_fields.html`) now ask: detailed marital status (single,
    match being arranged, engaged, married, remarried, separated, divorced, widowed), work (adds preparing for
    government exams and farming), where they live (metro, town, village, outside India), up to three concerns
    and one optional question. Children are asked only once married or after: the form hides the question and
    `Kundali.set_profile` stores "no" for single / arranging / engaged. Migration 0025. All of it chooses
    questions, wording and order only; no calculation changes.
    Engine (`stages.branch`, `life_questions`, `questions.json`): marriage branches arranging, engaged, separated;
    divorced or widowed from 60 read as family harmony; a minor is never asked "if you are married"; a first
    marriage window starts at 21. Children after_marriage / after_remarriage (never before the marriage window;
    asked up to 42, the end of the window range). Career exam_prep (selection window from the exam-year planets),
    own_business, farming, homemaker; no job-change question for those, students or 65+; no exam question for
    those already in government service. Business "owner" wording. Abroad residents get "settling where you
    are, or returning home". Village: "house or land". New timing answers: property.when, wealth.when. Married
    and engaged customers no longer get partner-finding advice (marriage.life / mangal / partner variants).
    Windows: never one with under 3 months left; work, money, property, married life, children's progress and
    health prefer the next ten years; a first job the usual age; studies near; a nearer window demoted by a
    readability rule is dropped, not shown second. Job change = career step is said in words ("the same stretch").
    Concerns (`core/interpret/concerns.py`): each chosen concern's two most direct answers lead the Top 10. The
    question is matched by English / Hindi / Hinglish keywords and answered as the report's chapter 1 ("Your
    Question") from the engine's own answers; the kundali page shows it with the answer locked. Fixed on the way:
    "your the Sun Mahadasha", "the the Sun", "house house" (`compose.tidy_en`).
    Checks: `scripts/life_matrix_audit.py` (made-up natives aged 16-80, every status, work, residence, concern and
    sample questions in three languages; rules written independently of the engine): 600 + 300 readings, 0
    failures, PDFs built in both languages. `report_metrics.py` unchanged apart from the marriage age floor 21.
    Tests: `LifeDetailsFormAndReadingTests`; two older tests updated for the new form text and window rule.
\r\n80. **Court cases and disputes (owner, 1 Dec).** Ticking "Court cases, disputes and rivals" shows "What is the
    dispute about?" (property/land/inheritance, family/marriage/divorce, money/business/partner, job/government,
    something else; `Kundali.dispute_type`, migration 0026). A question about a case ("Zameen ka case kab khatam
    hoga?") sets it from its words (`concerns.dispute_kind`). The rivals topic then opens with three answers
    (`life_questions._case_answers`): when the matter is better supported (dasha of the 11th and 1st lords, the
    3rd lord, Mars and harsh planets in the upachayas, as commonly taught; next ten years, never in the past);
    settle or pursue (capacity against opponents vs the 7th house of agreements: fight / settle / both / careful);
    and what the chart says about the dispute's own area (houses per kind, `CASE_HOUSES`; the reason is read from
    those houses). Every answer ends "decide every step with your lawyer"; the topic carries "Nothing here
    predicts what a court will decide". The matrix audit now also checks that no reading promises an outcome.
    Kept at three concerns (owner asked about more): a fourth and fifth would take the Top 10 slots that carry the
    current dasha and health for everyone.
    Browser check (1 Dec): in dispute answers the 7th house is named as agreements and open opponents
    (except the family case's own houses); the dispute-area answer cites only that dispute's houses, scored
    the way its label was; the 2nd house is "a house of wealth", no longer "a house of gains".
    Owner, 1 Dec: a question asking when the case ends ("kab khatam hoga", "faisla kab", "kab suljhega", "when
    will it end"; concerns.asks_close -> profile dispute_close) is answered "When can the dispute be brought to a
    close?": the same window, worded as the period most supportive for a close by settlement, compromise or
    decision, with what to ask the lawyer for in it; still never what or when a court will decide.

81. **Rashifal <year>, gochar pages and Sade Sati checker (owner, 8 Dec 2026).** New pages from the owner's question
    "what is trending": /rashifal/<year>/ and /rashifal/<year>/<sign>/ (yearly horoscope, 12 rashis, English and
    Hindi), /gochar/ (where Guru, Shani, Rahu and Ketu are now), /gochar/<shani|guru|rahu-ketu>/<year>/ and
    /sade-sati/ (by rashi, or by birth date and time read in IST). Engine: core/utils/gochar_year.py.
    * Astronomy: Lahiri, mean Rahu (what printed panchangs use), Swiss Ephemeris. Dates checked against PanchangBodh,
      Astroyogi, Jagannatha Hora and Drik Panchang (Rahu 5 Dec 2026 22:32; Guru 25 Jan / 26 Jun / 26 Nov 2027; Shani
      3 Jun, 9 Aug retro, 20 Oct, 24 Dec direct, 23 Feb 2028); GocharYearTests keeps them.
    * Astrology: Phaladeepika gochar from the Moon sign (Guru good in 2 5 7 9 11; Shani, Rahu, Ketu in 3 6 11), vedha by
      Guru and Shani only (the classical vedha table names the seven grahas; Rahu and Ketu block nothing), exaltation
      and debilitation, Sade Sati and Dhaiya. Months: the daily rashifal's score without the Moon, averaged per month.
    * Labels calibrated over 2020-2035 x 12 rashis (gochar_year.calibrate()): classical gochar has more unfavourable
      houses than favourable ones, so raw totals lean negative; tone ~20/30/30/20%, areas ~30/40/30%.
    * Review fixes before release: a month line named the Sun's unfavourable house for help that came from its
      favourable one; Shani's return to Pisces repeated every reading on the Shani page; Sade Sati phases now carry
      their dates. Tests also hold the 2027 Sade Sati table against published ones, and that no reading uses
      frightening words (owner's tone rule) and no Hindi reading carries English.
    * All text written for this site. Readings say they are general for a Moon sign and lead to the free kundali.
    * Indexing: yearly rashifal this year and the next two; gochar pages last year to three ahead; checker results
      noindex and kept out of robots ("/sade-sati/?").

82. **Yearly rashifal: eight life areas, karma rectifier, method page, reviewer (owner, 8 Dec 2026).** After comparing
    with AstroSage, Dr A K Tripathi, GaneshaSpeaks and Ishvaram (ours led on accuracy and method, trailed on depth and
    named authorship): each rashi page now reads career, money, love, marriage and family, education, property, travel
    and health from their own houses (main house weighted 1, others 0.6), Guru's 5/7/9 and Shani's 3/7/10 aspects on
    the main house, and the months when the area's karaka (Sun, Venus, Mercury, Mars; money and travel use the month's
    overall rating) is well placed; levels calibrated 2020-2035 (LIFE_CUTS, calibrate_life()). ~2,400 words a page.
    * Karma rectifier instead of a lucky colour or number (owner): conduct for the graha that needs most help that
      year, three actions and its day; "karma means conduct, not ritual".
    * "Must not instigate" (owner): the 6th-house readings no longer speak of rivals stepping back or victory; tests
      forbid enemy/defeat/victory/rival words (and शत्रु, विजय, ...) beside the fear words.
    * /rashifal/method/ (written here) with the rule tables generated from rashifal.GOOD and VEDHA; "Reviewed by
      Navneet Mishra" on the daily, yearly, gochar and Sade Sati pages, and reviewedBy in the page schema. No
      credentials are stated for the reviewer: add them in partials/reviewed_by.html when the owner gives them.
