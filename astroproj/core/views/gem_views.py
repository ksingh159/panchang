# core/views/gem_views.py
"""Gemstone pages: /rashi-ratna/ (the chart and buying guide) and /rashi-ratna/<sign>/ (one Lagna or Moon sign)."""
from django.http import Http404
from django.shortcuts import render

from datetime import date

from django.contrib.staticfiles import finders

from ..pdf import i18n
from ..utils import cities, gem_facts as gf, gem_text as gt, gemstones as g
from .seo_views import _hindi

__all__ = ["rashi_ratna", "rashi_ratna_sign"]

FAQ = [
    (("Which gemstone should I wear as per my kundali?", "कुंडली के अनुसार मुझे कौन सा रत्न धारण करना चाहिए?"),
     ("The usual method is to determine it from the Lagna (ascendant): the stone of the Lagna lord is the life stone, those of the "
      "5th and 9th lords are supportive, and stones of the 6th, 8th and 12th lords are avoided. Then the planet's "
      "house, strength and the running dasha are checked. Make your free kundali to see this for your own chart.",
      "सामान्य नियम लग्न से देखा जाता है: लग्न के स्वामी का रत्न जीवन रत्न है, पाँचवें और नौवें भाव के स्वामियों के रत्न सहायक हैं, और 6, 8, 12 भाव "
      "के स्वामियों के रत्न नहीं पहने जाते। फिर ग्रह का भाव, बल और चल रही दशा देखी जाती है। अपनी कुंडली के लिए यह देखने को "
      "मुफ़्त कुंडली बनाएँ।")),
    (("Lagna or rashi: which one decides the stone?", "रत्न लग्न से देखें या राशि से?"),
     ("Most classical astrologers decide by the Lagna, because the house lordships come from it. Many people only know "
      "their Moon sign (rashi), so we also show the same rule read from the Moon sign; when the two disagree, go by "
      "the Lagna.",
      "अधिकतर शास्त्रीय ज्योतिषी लग्न से तय करते हैं, क्योंकि भावों के स्वामी लग्न से ही बनते हैं। बहुत से लोग केवल अपनी "
      "चन्द्र राशि जानते हैं, इसलिए हम यही नियम राशि से भी दिखाते हैं; दोनों में अन्तर हो तो लग्न को मानें।")),
    (("Is there a gemstone everyone can wear?", "क्या कोई रत्न हर कोई पहन सकता है?"),
     ("By the tradition, no stone suits every chart: the same gem helps one Lagna and is avoided by another. Mantra and "
      "daan of a planet are the remedies that suit everyone and cost nothing.",
      "परम्परा के अनुसार कोई भी रत्न हर कुंडली के लिए ठीक नहीं: एक ही रत्न किसी लग्न के लिए शुभ और किसी के लिए वर्जित है। "
      "ग्रह का मंत्र और दान ही ऐसे उपाय हैं जो सबके लिए ठीक हैं और जिनमें कोई खर्च नहीं।")),
    (("How do I know a gemstone is real?", "रत्न असली है, यह कैसे पहचानें?"),
     ("Only a laboratory can tell. Buy with a report from an independent lab (GIA, IGI, GII or GTL/IIGJ Jaipur), check "
      "the report number on the lab's own website, and make sure it says natural and names any treatment. Home tests "
      "(water, fire, scratching) do not work and can damage the stone.",
      "यह केवल लैब बता सकती है। स्वतंत्र लैब (GIA, IGI, GII या GTL/IIGJ जयपुर) की रिपोर्ट के साथ खरीदें, रिपोर्ट नम्बर लैब की "
      "अपनी वेबसाइट पर जाँचें, और देखें कि उसमें natural लिखा हो और हर उपचार (treatment) बताया गया हो। पानी, आग या खरोंच "
      "वाले घरेलू परीक्षण काम नहीं करते और रत्न को नुकसान पहुँचा सकते हैं।")),
    (("Which book says which gem is for which planet?", "किस ग्रन्थ में लिखा है कि किस ग्रह का कौन सा रत्न है?"),
     ("*Jataka Parijata* (chapter 2, verse 21) names the nine: ruby for the Sun, pearl for the Moon, coral for Mars, "
      "emerald for Mercury, pukhraj for Jupiter, diamond for Venus, neelam for Saturn, gomed for Rahu and cat's eye for "
      "Ketu, and asks that each be flawless. *Brihat Samhita* (ch. 80-83) and the *Garuda Purana* (from ch. 68) teach how "
      "to judge a gem's quality.",
      "जातक पारिजात (अध्याय 2, श्लोक 21) नौ रत्न बताता है: सूर्य का माणिक, चन्द्रमा का मोती, मंगल का मूंगा, बुध का पन्ना, "
      "गुरु का पुखराज, शुक्र का हीरा, शनि का नीलम, राहु का गोमेद और केतु का लहसुनिया, और कहता है कि रत्न निर्दोष हो। "
      "*बृहत् संहिता* (अध्याय 80-83) और *गरुड़ पुराण* (अध्याय 68 से) रत्न की परख सिखाते हैं।")),
    (("How many ratti or carats should the stone be?", "रत्न कितने रत्ती या कैरेट का होना चाहिए?"),
     ("The classical texts give no rule linking a gem's weight to the wearer's body weight; they weigh gems only to "
      "price them. Choose quality first, a stone of good colour and clarity, and let size follow your budget and "
      "taste. The tradition does ask that the stone touch the skin, so choose an open-back setting.",
      "शास्त्रीय ग्रन्थों में रत्न के वज़न को पहनने वाले के शरीर के वज़न से जोड़ने का कोई नियम नहीं; वे रत्न को केवल उसका मूल्य "
      "तय करने के लिए तौलते हैं। पहले गुणवत्ता चुनें, अच्छे रंग और स्वच्छता वाला रत्न, और आकार अपने बजट और रुचि से तय करें। "
      "परम्परा यह ज़रूर कहती है कि रत्न त्वचा को छुए, इसलिए नीचे से खुली जड़ाई चुनें।")),
    (("How long does a gemstone take to show its effect?", "रत्न का असर कितने दिन में दिखता है?"),
     ("The classical texts do not give a period. Figures like thirty days come from sellers and individual "
      "astrologers. In Jyotish, results are read through the dasha and transits of the planet concerned.",
      "शास्त्रीय ग्रन्थ कोई अवधि नहीं बताते। तीस दिन जैसी संख्याएँ विक्रेताओं और अलग-अलग ज्योतिषियों से आती हैं। ज्योतिष में फल उस "
      "ग्रह की दशा और गोचर से पढ़ा जाता है।")),
]


def _photo(slug):
    """(static path, credit dict) for the gem's reference photo under static/img/gems/, or (None, None)."""
    name = f"img/gems/{slug}.jpg"
    if not finders.find(name):
        return None, None
    c = gt.PHOTOS.get(slug)
    return name, ({"file": c[0], "author": c[1], "license": c[2], "url": c[3]} if c else None)


def _dates(planet, place, hindi):
    i = 1 if hindi else 0
    out = []
    for x in gf.wearing_dates(planet, place, date.today()):
        out.append({"date": x["date"], "best": x["best"], "nakshatra": i18n.nakshatra(x["nakshatra"], "hi" if hindi else "en"),
                    "tithi": i18n.terms(x["tithi"], "hi") if hindi else x["tithi"],
                    "time": f"{x['sunrise']:%H:%M}–{x['hora_end']:%H:%M}" if planet in g.SEVEN else None})
    return out


def _gem_row(planet, hindi, place=None):
    i = 1 if hindi else 0
    x, t = g.GEMS[planet], gt.GEM_TEXT[planet]
    photo, credit = _photo(x["slug"])
    return {"planet": planet, "planet_name": g.PLANET[planet][i], "name": x["name"][i], "slug": x["slug"],
            "metal": x["metal"][i], "finger": x["finger"][i], "day": x["day"][i], "mantra": x["mantra"],
            "daan": x["daan"][i], "sanskrit": gf.SANSKRIT[planet],
            "intro": t["intro"][i], "judge": t["judge"][i], "fakes": t["fakes"][i],
            "varieties": [(n[i], d[i], pr[i]) for n, d, pr in t["varieties"]],
            "photo": photo, "credit": credit, "dates": _dates(planet, place, hindi) if place else []}


def _sign_rows(asc, hindi, place=None):
    i = 1 if hindi else 0
    res = g.for_lagna(asc)
    good = [dict(_gem_row(x["planet"], hindi, place), role=g.ROLE[x["role"]][i], houses=g.houses_text(x["houses"], hindi),
                 yogakaraka=x["yogakaraka"], mixed=x["mixed"]) for x in res["good"]]
    avoid = [dict(_gem_row(x["planet"], hindi), houses=g.houses_text(x["houses"], hindi)) for x in res["avoid"]]
    neutral = [_gem_row(p, hindi) for p in res["neutral"]]
    return good, avoid, neutral


def _sign_story(asc, hindi):
    """A paragraph written for one Lagna: which sign falls in the 5th and 9th, who rules them, the yogakaraka, and why
    each avoided stone is avoided. Unique per sign page."""
    L = g.lords(asc)
    res = g.for_lagna(asc)
    i = 1 if hindi else 0
    sg = lambda h: g.SIGNS[(asc + h - 1) % 12][i]  # noqa: E731
    pl = lambda p: g.PLANET[p][i]  # noqa: E731
    gm = lambda p: g.GEMS[p]["name"][i]  # noqa: E731
    out = []
    if hindi:
        out.append(f"{sg(1)} लग्न का स्वामी {pl(L[1])} है, इसलिए {gm(L[1])} इस लग्न का जीवन रत्न है। पाँचवें भाव में {sg(5)} राशि "
                   f"आती है, जिसका स्वामी {pl(L[5])} है, और नौवें भाव में {sg(9)}, जिसका स्वामी {pl(L[9])} है।")
        for x in res["good"]:
            if x["yogakaraka"]:
                out.append(f"{pl(x['planet'])} एक केन्द्र और एक त्रिकोण दोनों का स्वामी है, इसलिए यह इस लग्न का योगकारक, यानी सबसे शुभ ग्रह "
                           f"है, और {gm(x['planet'])} विशेष रूप से अनुकूल माना जाता है।")
            elif x["mixed"]:
                bad = [h for h in x["houses"] if h in (6, 8, 12)]
                out.append(f"{pl(x['planet'])} साथ में {g.houses_text(bad, True)} का भी स्वामी है, इसलिए {gm(x['planet'])} पूरी कुंडली "
                           "देखकर ही पहनें।")
        for a in res["avoid"]:
            out.append(f"{pl(a['planet'])} यहाँ {g.houses_text(a['houses'], True)} का स्वामी है, इसलिए {gm(a['planet'])} सामान्यतः नहीं पहना "
                       "जाता।")
    else:
        out.append(f"For {sg(1)} Lagna the ascendant is ruled by {pl(L[1])}, so {gm(L[1]).lower()} is the life stone. The 5th "
                   f"house falls in {sg(5)}, ruled by {pl(L[5])}, and the 9th in {sg(9)}, ruled by {pl(L[9])}.")
        for x in res["good"]:
            if x["yogakaraka"]:
                out.append(f"{pl(x['planet'])} rules both a kendra (an angular house) and a trikona, which makes it the "
                           f"yogakaraka, the most favourable planet for this Lagna, and {gm(x['planet']).lower()} an "
                           "especially suitable stone.")
            elif x["mixed"]:
                bad = [h for h in x["houses"] if h in (6, 8, 12)]
                out.append(f"{pl(x['planet'])} also rules the {g.houses_text(bad, False)}, so {gm(x['planet']).lower()} "
                           "should be worn only after a full reading of the chart.")
        for a in res["avoid"]:
            out.append(f"{pl(a['planet'])} rules the {g.houses_text(a['houses'], False)} here, so "
                       f"{gm(a['planet']).lower()} is usually avoided.")
    return " ".join(out)


def _place(request):
    c = cities.get((request.GET.get("city") or "").strip().lower())
    return c or cities.get(cities.DEFAULT)


def _common(request):
    hindi = _hindi(request)
    i = 1 if hindi else 0
    place = _place(request)
    return hindi, i, {"hindi": hindi, "labs": g.LABS, "place": place, "place_name": place["name"][i],
                      "city_choices": [(c["key"], c["name"][i]) for c in cities.CITIES if c.get("tz") == "Asia/Kolkata"],
                      "books": [(b[i], d[i], link) for b, d, link in gf.BOOKS],
                      "price_sources": gt.PRICE_SOURCES,
                      "published": date.fromisoformat(gt.PUBLISHED), "updated": date.fromisoformat(gt.UPDATED), "verse": gf.VERSE, "verse_meaning": gf.VERSE_MEANING[i],
                      "fakes": [x[i] for x in gt.FAKES], "wear": [x[i] for x in gt.WEAR], "after": gt.AFTER[i],
                      "quality": gt.QUALITY[i], "size": gt.SIZE[i], "ratti": gt.RATTI[i],
                      "cert": [(f[i], v, m[i]) for f, v, m in gt.CERT_FIELDS], "cert_note": gt.CERT_NOTE[i],
                      "ri_sg": [(n[i], r if isinstance(r, str) else r[i], sgv if isinstance(sgv, str) else sgv[i])
                                for n, r, sgv in gt.RI_SG],
                      "treat_ladder": [x[i] for x in gt.TREAT_LADDER], "treat_emerald": gt.TREAT_EMERALD[i],
                      "report_genuine": [x[i] for x in gt.REPORT_GENUINE], "other_labs": gt.OTHER_LABS[i],
                      "price_note": gt.PRICE_NOTE[i], "price_date": gt.PRICE_DATE[i],
                      "signs": [{"slug": s, "name": g.SIGNS[n][i], "n": n} for n, s in enumerate(g.SIGN_SLUGS)]}


def rashi_ratna(request):
    hindi, i, ctx = _common(request)
    table = []
    for n, slug in enumerate(g.SIGN_SLUGS):
        good, avoid, _ = _sign_rows(n, hindi)
        table.append({"slug": slug, "name": g.SIGNS[n][i], "good": good, "avoid": avoid})
    ctx.update({"table": table, "gems": [_gem_row(p, hindi, ctx["place"]) for p in g.ORDER],
                "faq": [(q[i], a[i]) for q, a in FAQ]})
    return render(request, "seo/rashi_ratna.html", ctx)


def rashi_ratna_sign(request, sign):
    if sign not in g.SIGN_SLUGS:
        raise Http404("Unknown sign")
    hindi, i, ctx = _common(request)
    n = g.SIGN_SLUGS.index(sign)
    good, avoid, neutral = _sign_rows(n, hindi, ctx["place"])
    ctx.update({"story": _sign_story(n, hindi), "sign": {"slug": sign, "name": g.SIGNS[n][i], "en": g.SIGNS[n][0], "hi": g.SIGNS[n][1], "n": n},
                "good": good, "avoid": avoid, "neutral": neutral,
                "prev": g.SIGN_SLUGS[(n - 1) % 12], "next": g.SIGN_SLUGS[(n + 1) % 12],
                "prev_name": g.SIGNS[(n - 1) % 12][i], "next_name": g.SIGNS[(n + 1) % 12][i]})
    return render(request, "seo/rashi_ratna_sign.html", ctx)
