# Festival article reconciliation and edit index

The live page pattern remains `/festivals/<year>/<slug>/`, with Hindi under `/hi/festivals/<year>/<slug>/`. The registry in `core/utils/festival_calculations.py` defines the slugs. Each Markdown file is loaded by `core/utils/festival_about.py`. Edit the two linked files for a festival and redeploy or restart the app to clear the rendered-article cache. Dates, tithis and muhurats come from the Panchang engine and should not be entered in the articles.

## Reconciliation

- Existing festival slugs: **104**.
- Supplied articles mapped to existing slugs: **98 bilingual pairs**.
- New bilingual articles for gaps: **6 pairs** (adhik-maas, annapurna-jayanti, bhishma-ashtami, kharmas, padmini-ekadashi, parama-ekadashi).
- Supplied articles without existing pages: **11 pairs** (dattatreya-jayanti, gangaur, gudi-padwa, onam, radha-ashtami, sakat-chauth, shani-jayanti, sheetala-ashtami, ugadi, varalakshmi-vrat, vishwakarma-puja).
- Richer existing English bodies retained: **14**.
- All supplied 2027 example dates were removed from article prose; the page's calculated date remains authoritative.

## Every existing festival page

| Slug | English file | Hindi file | Content source |
| --- | --- | --- | --- |
| `adhik-maas` | [Edit English](../core/content/festivals/adhik-maas.md) | [Edit Hindi](../core/content/festivals/adhik-maas.hi.md) | New article |
| `ahoi-ashtami` | [Edit English](../core/content/festivals/ahoi-ashtami.md) | [Edit Hindi](../core/content/festivals/ahoi-ashtami.hi.md) | Supplied bilingual pair |
| `aja-ekadashi` | [Edit English](../core/content/festivals/aja-ekadashi.md) | [Edit Hindi](../core/content/festivals/aja-ekadashi.hi.md) | Supplied bilingual pair |
| `akshaya-navami` | [Edit English](../core/content/festivals/akshaya-navami.md) | [Edit Hindi](../core/content/festivals/akshaya-navami.hi.md) | Supplied bilingual pair |
| `akshaya-tritiya` | [Edit English](../core/content/festivals/akshaya-tritiya.md) | [Edit Hindi](../core/content/festivals/akshaya-tritiya.hi.md) | Supplied bilingual pair |
| `amalaki-ekadashi` | [Edit English](../core/content/festivals/amalaki-ekadashi.md) | [Edit Hindi](../core/content/festivals/amalaki-ekadashi.hi.md) | Supplied bilingual pair |
| `amavasya` | [Edit English](../core/content/festivals/amavasya.md) | [Edit Hindi](../core/content/festivals/amavasya.hi.md) | Existing English retained; supplied Hindi and illustrations |
| `anant-chaturdashi` | [Edit English](../core/content/festivals/anant-chaturdashi.md) | [Edit Hindi](../core/content/festivals/anant-chaturdashi.hi.md) | Supplied bilingual pair |
| `annapurna-jayanti` | [Edit English](../core/content/festivals/annapurna-jayanti.md) | [Edit Hindi](../core/content/festivals/annapurna-jayanti.hi.md) | New article |
| `apara-ekadashi` | [Edit English](../core/content/festivals/apara-ekadashi.md) | [Edit Hindi](../core/content/festivals/apara-ekadashi.hi.md) | Supplied bilingual pair |
| `bhai-dooj` | [Edit English](../core/content/festivals/bhai-dooj.md) | [Edit Hindi](../core/content/festivals/bhai-dooj.hi.md) | Supplied bilingual pair |
| `bhishma-ashtami` | [Edit English](../core/content/festivals/bhishma-ashtami.md) | [Edit Hindi](../core/content/festivals/bhishma-ashtami.hi.md) | New article |
| `buddha-purnima` | [Edit English](../core/content/festivals/buddha-purnima.md) | [Edit Hindi](../core/content/festivals/buddha-purnima.hi.md) | Supplied bilingual pair |
| `chaitra-navratri` | [Edit English](../core/content/festivals/chaitra-navratri.md) | [Edit Hindi](../core/content/festivals/chaitra-navratri.hi.md) | Supplied bilingual pair |
| `chhath-kharna` | [Edit English](../core/content/festivals/chhath-kharna.md) | [Edit Hindi](../core/content/festivals/chhath-kharna.hi.md) | Supplied bilingual pair |
| `chhath-nahay-khay` | [Edit English](../core/content/festivals/chhath-nahay-khay.md) | [Edit Hindi](../core/content/festivals/chhath-nahay-khay.hi.md) | Supplied bilingual pair |
| `chhath-puja-sandhya-arghya` | [Edit English](../core/content/festivals/chhath-puja-sandhya-arghya.md) | [Edit Hindi](../core/content/festivals/chhath-puja-sandhya-arghya.hi.md) | Supplied bilingual pair |
| `chhath-usha-arghya` | [Edit English](../core/content/festivals/chhath-usha-arghya.md) | [Edit Hindi](../core/content/festivals/chhath-usha-arghya.hi.md) | Supplied bilingual pair |
| `dev-deepawali` | [Edit English](../core/content/festivals/dev-deepawali.md) | [Edit Hindi](../core/content/festivals/dev-deepawali.hi.md) | Supplied bilingual pair |
| `devshayani-ekadashi` | [Edit English](../core/content/festivals/devshayani-ekadashi.md) | [Edit Hindi](../core/content/festivals/devshayani-ekadashi.hi.md) | Supplied bilingual pair |
| `devutthana-ekadashi` | [Edit English](../core/content/festivals/devutthana-ekadashi.md) | [Edit Hindi](../core/content/festivals/devutthana-ekadashi.hi.md) | Existing English retained; supplied Hindi and illustrations |
| `dhanteras` | [Edit English](../core/content/festivals/dhanteras.md) | [Edit Hindi](../core/content/festivals/dhanteras.hi.md) | Supplied bilingual pair |
| `dhanu-sankranti` | [Edit English](../core/content/festivals/dhanu-sankranti.md) | [Edit Hindi](../core/content/festivals/dhanu-sankranti.hi.md) | Supplied bilingual pair |
| `diwali` | [Edit English](../core/content/festivals/diwali.md) | [Edit Hindi](../core/content/festivals/diwali.hi.md) | Existing English retained; supplied Hindi and illustrations |
| `durga-ashtami` | [Edit English](../core/content/festivals/durga-ashtami.md) | [Edit Hindi](../core/content/festivals/durga-ashtami.hi.md) | Existing English retained; supplied Hindi and illustrations |
| `ganesh-chaturthi` | [Edit English](../core/content/festivals/ganesh-chaturthi.md) | [Edit Hindi](../core/content/festivals/ganesh-chaturthi.hi.md) | Supplied bilingual pair |
| `ganga-dussehra` | [Edit English](../core/content/festivals/ganga-dussehra.md) | [Edit Hindi](../core/content/festivals/ganga-dussehra.hi.md) | Supplied bilingual pair |
| `ganga-saptami` | [Edit English](../core/content/festivals/ganga-saptami.md) | [Edit Hindi](../core/content/festivals/ganga-saptami.hi.md) | Supplied bilingual pair |
| `govardhan-puja` | [Edit English](../core/content/festivals/govardhan-puja.md) | [Edit Hindi](../core/content/festivals/govardhan-puja.hi.md) | Supplied bilingual pair |
| `guru-purnima` | [Edit English](../core/content/festivals/guru-purnima.md) | [Edit Hindi](../core/content/festivals/guru-purnima.hi.md) | Supplied bilingual pair |
| `hanuman-jayanti` | [Edit English](../core/content/festivals/hanuman-jayanti.md) | [Edit Hindi](../core/content/festivals/hanuman-jayanti.hi.md) | Supplied bilingual pair |
| `hariyali-teej` | [Edit English](../core/content/festivals/hariyali-teej.md) | [Edit Hindi](../core/content/festivals/hariyali-teej.hi.md) | Supplied bilingual pair |
| `hartalika-teej` | [Edit English](../core/content/festivals/hartalika-teej.md) | [Edit Hindi](../core/content/festivals/hartalika-teej.hi.md) | Supplied bilingual pair |
| `holashtak` | [Edit English](../core/content/festivals/holashtak.md) | [Edit Hindi](../core/content/festivals/holashtak.hi.md) | Supplied bilingual pair |
| `holi` | [Edit English](../core/content/festivals/holi.md) | [Edit Hindi](../core/content/festivals/holi.hi.md) | Supplied bilingual pair |
| `holika-dahan` | [Edit English](../core/content/festivals/holika-dahan.md) | [Edit Hindi](../core/content/festivals/holika-dahan.hi.md) | Supplied bilingual pair |
| `indira-ekadashi` | [Edit English](../core/content/festivals/indira-ekadashi.md) | [Edit Hindi](../core/content/festivals/indira-ekadashi.hi.md) | Supplied bilingual pair |
| `jagannath-rath-yatra` | [Edit English](../core/content/festivals/jagannath-rath-yatra.md) | [Edit Hindi](../core/content/festivals/jagannath-rath-yatra.hi.md) | Supplied bilingual pair |
| `jaya-ekadashi` | [Edit English](../core/content/festivals/jaya-ekadashi.md) | [Edit Hindi](../core/content/festivals/jaya-ekadashi.hi.md) | Supplied bilingual pair |
| `kajari-teej` | [Edit English](../core/content/festivals/kajari-teej.md) | [Edit Hindi](../core/content/festivals/kajari-teej.hi.md) | Supplied bilingual pair |
| `kalabhairav-jayanti` | [Edit English](../core/content/festivals/kalabhairav-jayanti.md) | [Edit Hindi](../core/content/festivals/kalabhairav-jayanti.hi.md) | Existing English retained; supplied Hindi and illustrations |
| `kamada-ekadashi` | [Edit English](../core/content/festivals/kamada-ekadashi.md) | [Edit Hindi](../core/content/festivals/kamada-ekadashi.hi.md) | Supplied bilingual pair |
| `kamika-ekadashi` | [Edit English](../core/content/festivals/kamika-ekadashi.md) | [Edit Hindi](../core/content/festivals/kamika-ekadashi.hi.md) | Supplied bilingual pair |
| `kanya-sankranti` | [Edit English](../core/content/festivals/kanya-sankranti.md) | [Edit Hindi](../core/content/festivals/kanya-sankranti.hi.md) | Supplied bilingual pair |
| `karka-sankranti` | [Edit English](../core/content/festivals/karka-sankranti.md) | [Edit Hindi](../core/content/festivals/karka-sankranti.hi.md) | Supplied bilingual pair |
| `karwa-chauth` | [Edit English](../core/content/festivals/karwa-chauth.md) | [Edit Hindi](../core/content/festivals/karwa-chauth.hi.md) | Supplied bilingual pair |
| `kharmas` | [Edit English](../core/content/festivals/kharmas.md) | [Edit Hindi](../core/content/festivals/kharmas.hi.md) | New article |
| `krishna-janmashtami` | [Edit English](../core/content/festivals/krishna-janmashtami.md) | [Edit Hindi](../core/content/festivals/krishna-janmashtami.hi.md) | Supplied bilingual pair |
| `kumbha-sankranti` | [Edit English](../core/content/festivals/kumbha-sankranti.md) | [Edit Hindi](../core/content/festivals/kumbha-sankranti.hi.md) | Supplied bilingual pair |
| `lohri` | [Edit English](../core/content/festivals/lohri.md) | [Edit Hindi](../core/content/festivals/lohri.hi.md) | Supplied bilingual pair |
| `magha-purnima` | [Edit English](../core/content/festivals/magha-purnima.md) | [Edit Hindi](../core/content/festivals/magha-purnima.hi.md) | Supplied bilingual pair |
| `maha-navami` | [Edit English](../core/content/festivals/maha-navami.md) | [Edit Hindi](../core/content/festivals/maha-navami.hi.md) | Supplied bilingual pair |
| `maha-shivaratri` | [Edit English](../core/content/festivals/maha-shivaratri.md) | [Edit Hindi](../core/content/festivals/maha-shivaratri.hi.md) | Supplied bilingual pair |
| `makar-sankranti` | [Edit English](../core/content/festivals/makar-sankranti.md) | [Edit Hindi](../core/content/festivals/makar-sankranti.hi.md) | Supplied bilingual pair |
| `masik-durgashtami` | [Edit English](../core/content/festivals/masik-durgashtami.md) | [Edit Hindi](../core/content/festivals/masik-durgashtami.hi.md) | Supplied bilingual pair |
| `masik-shivaratri` | [Edit English](../core/content/festivals/masik-shivaratri.md) | [Edit Hindi](../core/content/festivals/masik-shivaratri.hi.md) | Supplied bilingual pair |
| `mauni-amavasya` | [Edit English](../core/content/festivals/mauni-amavasya.md) | [Edit Hindi](../core/content/festivals/mauni-amavasya.hi.md) | Supplied bilingual pair |
| `meena-sankranti` | [Edit English](../core/content/festivals/meena-sankranti.md) | [Edit Hindi](../core/content/festivals/meena-sankranti.hi.md) | Supplied bilingual pair |
| `mesha-sankranti` | [Edit English](../core/content/festivals/mesha-sankranti.md) | [Edit Hindi](../core/content/festivals/mesha-sankranti.hi.md) | Supplied bilingual pair |
| `mithuna-sankranti` | [Edit English](../core/content/festivals/mithuna-sankranti.md) | [Edit Hindi](../core/content/festivals/mithuna-sankranti.hi.md) | Supplied bilingual pair |
| `mohini-ekadashi` | [Edit English](../core/content/festivals/mohini-ekadashi.md) | [Edit Hindi](../core/content/festivals/mohini-ekadashi.hi.md) | Supplied bilingual pair |
| `mokshada-ekadashi` | [Edit English](../core/content/festivals/mokshada-ekadashi.md) | [Edit Hindi](../core/content/festivals/mokshada-ekadashi.hi.md) | Supplied bilingual pair |
| `nag-panchami` | [Edit English](../core/content/festivals/nag-panchami.md) | [Edit Hindi](../core/content/festivals/nag-panchami.hi.md) | Supplied bilingual pair |
| `narak-chaturdashi` | [Edit English](../core/content/festivals/narak-chaturdashi.md) | [Edit Hindi](../core/content/festivals/narak-chaturdashi.hi.md) | Supplied bilingual pair |
| `narasimha-jayanti` | [Edit English](../core/content/festivals/narasimha-jayanti.md) | [Edit Hindi](../core/content/festivals/narasimha-jayanti.hi.md) | Supplied bilingual pair |
| `nirjala-ekadashi` | [Edit English](../core/content/festivals/nirjala-ekadashi.md) | [Edit Hindi](../core/content/festivals/nirjala-ekadashi.hi.md) | Supplied bilingual pair |
| `padmini-ekadashi` | [Edit English](../core/content/festivals/padmini-ekadashi.md) | [Edit Hindi](../core/content/festivals/padmini-ekadashi.hi.md) | New article |
| `papankusha-ekadashi` | [Edit English](../core/content/festivals/papankusha-ekadashi.md) | [Edit Hindi](../core/content/festivals/papankusha-ekadashi.hi.md) | Existing English retained; supplied Hindi and illustrations |
| `papmochani-ekadashi` | [Edit English](../core/content/festivals/papmochani-ekadashi.md) | [Edit Hindi](../core/content/festivals/papmochani-ekadashi.hi.md) | Supplied bilingual pair |
| `parama-ekadashi` | [Edit English](../core/content/festivals/parama-ekadashi.md) | [Edit Hindi](../core/content/festivals/parama-ekadashi.hi.md) | New article |
| `parivartini-ekadashi` | [Edit English](../core/content/festivals/parivartini-ekadashi.md) | [Edit Hindi](../core/content/festivals/parivartini-ekadashi.hi.md) | Supplied bilingual pair |
| `pausha-putrada-ekadashi` | [Edit English](../core/content/festivals/pausha-putrada-ekadashi.md) | [Edit Hindi](../core/content/festivals/pausha-putrada-ekadashi.hi.md) | Existing English retained; supplied Hindi and illustrations |
| `pitru-paksha` | [Edit English](../core/content/festivals/pitru-paksha.md) | [Edit Hindi](../core/content/festivals/pitru-paksha.hi.md) | Existing English retained; supplied Hindi and illustrations |
| `pitru-paksha-begins` | [Edit English](../core/content/festivals/pitru-paksha-begins.md) | [Edit Hindi](../core/content/festivals/pitru-paksha-begins.hi.md) | Supplied bilingual pair |
| `pradosh-vrat` | [Edit English](../core/content/festivals/pradosh-vrat.md) | [Edit Hindi](../core/content/festivals/pradosh-vrat.hi.md) | Supplied bilingual pair |
| `purnima` | [Edit English](../core/content/festivals/purnima.md) | [Edit Hindi](../core/content/festivals/purnima.hi.md) | Existing English retained; supplied Hindi and illustrations |
| `raksha-bandhan` | [Edit English](../core/content/festivals/raksha-bandhan.md) | [Edit Hindi](../core/content/festivals/raksha-bandhan.hi.md) | Supplied bilingual pair |
| `rama-ekadashi` | [Edit English](../core/content/festivals/rama-ekadashi.md) | [Edit Hindi](../core/content/festivals/rama-ekadashi.hi.md) | Supplied bilingual pair |
| `rama-navami` | [Edit English](../core/content/festivals/rama-navami.md) | [Edit Hindi](../core/content/festivals/rama-navami.hi.md) | Supplied bilingual pair |
| `ratha-saptami` | [Edit English](../core/content/festivals/ratha-saptami.md) | [Edit Hindi](../core/content/festivals/ratha-saptami.hi.md) | Supplied bilingual pair |
| `rishi-panchami` | [Edit English](../core/content/festivals/rishi-panchami.md) | [Edit Hindi](../core/content/festivals/rishi-panchami.hi.md) | Supplied bilingual pair |
| `sankashti-chaturthi` | [Edit English](../core/content/festivals/sankashti-chaturthi.md) | [Edit Hindi](../core/content/festivals/sankashti-chaturthi.hi.md) | Supplied bilingual pair |
| `saphala-ekadashi` | [Edit English](../core/content/festivals/saphala-ekadashi.md) | [Edit Hindi](../core/content/festivals/saphala-ekadashi.hi.md) | Existing English retained; supplied Hindi and illustrations |
| `sarva-pitru-amavasya` | [Edit English](../core/content/festivals/sarva-pitru-amavasya.md) | [Edit Hindi](../core/content/festivals/sarva-pitru-amavasya.hi.md) | Supplied bilingual pair |
| `sawan-somvar` | [Edit English](../core/content/festivals/sawan-somvar.md) | [Edit Hindi](../core/content/festivals/sawan-somvar.hi.md) | Existing English retained; supplied Hindi and illustrations |
| `sharad-navratri` | [Edit English](../core/content/festivals/sharad-navratri.md) | [Edit Hindi](../core/content/festivals/sharad-navratri.hi.md) | Supplied bilingual pair |
| `sharad-purnima` | [Edit English](../core/content/festivals/sharad-purnima.md) | [Edit Hindi](../core/content/festivals/sharad-purnima.hi.md) | Existing English retained; supplied Hindi and illustrations |
| `shattila-ekadashi` | [Edit English](../core/content/festivals/shattila-ekadashi.md) | [Edit Hindi](../core/content/festivals/shattila-ekadashi.hi.md) | Supplied bilingual pair |
| `shravana-putrada-ekadashi` | [Edit English](../core/content/festivals/shravana-putrada-ekadashi.md) | [Edit Hindi](../core/content/festivals/shravana-putrada-ekadashi.hi.md) | Supplied bilingual pair |
| `simha-sankranti` | [Edit English](../core/content/festivals/simha-sankranti.md) | [Edit Hindi](../core/content/festivals/simha-sankranti.hi.md) | Supplied bilingual pair |
| `sita-navami` | [Edit English](../core/content/festivals/sita-navami.md) | [Edit Hindi](../core/content/festivals/sita-navami.hi.md) | Supplied bilingual pair |
| `tula-sankranti` | [Edit English](../core/content/festivals/tula-sankranti.md) | [Edit Hindi](../core/content/festivals/tula-sankranti.hi.md) | Supplied bilingual pair |
| `tulsi-vivah` | [Edit English](../core/content/festivals/tulsi-vivah.md) | [Edit Hindi](../core/content/festivals/tulsi-vivah.hi.md) | Existing English retained; supplied Hindi and illustrations |
| `utpanna-ekadashi` | [Edit English](../core/content/festivals/utpanna-ekadashi.md) | [Edit Hindi](../core/content/festivals/utpanna-ekadashi.hi.md) | Supplied bilingual pair |
| `varuthini-ekadashi` | [Edit English](../core/content/festivals/varuthini-ekadashi.md) | [Edit Hindi](../core/content/festivals/varuthini-ekadashi.hi.md) | Supplied bilingual pair |
| `vasant-panchami` | [Edit English](../core/content/festivals/vasant-panchami.md) | [Edit Hindi](../core/content/festivals/vasant-panchami.hi.md) | Supplied bilingual pair |
| `vat-savitri-vrat` | [Edit English](../core/content/festivals/vat-savitri-vrat.md) | [Edit Hindi](../core/content/festivals/vat-savitri-vrat.hi.md) | Supplied bilingual pair |
| `vijaya-dashami` | [Edit English](../core/content/festivals/vijaya-dashami.md) | [Edit Hindi](../core/content/festivals/vijaya-dashami.hi.md) | Existing English retained; supplied Hindi and illustrations |
| `vijaya-ekadashi` | [Edit English](../core/content/festivals/vijaya-ekadashi.md) | [Edit Hindi](../core/content/festivals/vijaya-ekadashi.hi.md) | Supplied bilingual pair |
| `vinayaka-chaturthi` | [Edit English](../core/content/festivals/vinayaka-chaturthi.md) | [Edit Hindi](../core/content/festivals/vinayaka-chaturthi.hi.md) | Supplied bilingual pair |
| `vivah-panchami` | [Edit English](../core/content/festivals/vivah-panchami.md) | [Edit Hindi](../core/content/festivals/vivah-panchami.hi.md) | Supplied bilingual pair |
| `vrishabha-sankranti` | [Edit English](../core/content/festivals/vrishabha-sankranti.md) | [Edit Hindi](../core/content/festivals/vrishabha-sankranti.hi.md) | Supplied bilingual pair |
| `vrishchika-sankranti` | [Edit English](../core/content/festivals/vrishchika-sankranti.md) | [Edit Hindi](../core/content/festivals/vrishchika-sankranti.hi.md) | Supplied bilingual pair |
| `yogini-ekadashi` | [Edit English](../core/content/festivals/yogini-ekadashi.md) | [Edit Hindi](../core/content/festivals/yogini-ekadashi.hi.md) | Supplied bilingual pair |

## Supplied but not registered

These eleven articles were not published as new festival URLs. Their source Markdown remains in the six ZIP archives for future editorial decisions: `dattatreya-jayanti`, `gangaur`, `gudi-padwa`, `onam`, `radha-ashtami`, `sakat-chauth`, `shani-jayanti`, `sheetala-ashtami`, `ugadi`, `varalakshmi-vrat`, `vishwakarma-puja`.

## Images and validation

Images live under `static/images/festivals/<slug>/`; the four new diagrams are in the matching named directories. Run `python scripts/verify_festival_content.py` to check the full registry, both languages, local images, duplicate bodies, fixed-year prose and internal festival links.
