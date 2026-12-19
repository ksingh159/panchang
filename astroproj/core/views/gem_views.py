# core/views/gem_views.py
"""Gemstone pages: /rashi-ratna/ (the chart and buying guide) and /rashi-ratna/<sign>/ (one Lagna or Moon sign)."""
from django.http import Http404
from django.shortcuts import render

from datetime import date

from django.contrib.staticfiles import finders

from ..pdf import i18n
from ..utils import cities, gem_facts as gf, gemstones as g
from .seo_views import _hindi

__all__ = ["rashi_ratna", "rashi_ratna_sign"]

FAQ = [
    (("Which gemstone should I wear as per my kundali?", "कुंडली के अनुसार मुझे कौन सा रत्न धारण करना चाहिए?"),
     ("The usual rule reads it from the Lagna (ascendant): the stone of the Lagna lord is the life stone, those of the "
      "5th and 9th lords are supportive, and stones of the 6th, 8th and 12th lords are avoided. Then the planet's "
      "house, strength and the running dasha are checked. Make your free kundali to see this for your own chart.",
      "सामान्य नियम लग्न से देखा जाता है: लग्नेश का रत्न जीवन रत्न है, पंचमेश और नवमेश के रत्न सहायक हैं, और 6, 8, 12 भाव "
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
     ("Jataka Parijata (chapter 2, verse 21) names the nine: ruby for the Sun, pearl for the Moon, coral for Mars, "
      "emerald for Mercury, pukhraj for Jupiter, diamond for Venus, neelam for Saturn, gomed for Rahu and cat's eye for "
      "Ketu, and asks that each be flawless. Brihat Samhita (ch. 80-83) and the Garuda Purana (from ch. 68) teach how "
      "to judge a gem's quality.",
      "जातक पारिजात (अध्याय 2, श्लोक 21) नौ रत्न बताता है: सूर्य का माणिक, चन्द्रमा का मोती, मंगल का मूंगा, बुध का पन्ना, "
      "गुरु का पुखराज, शुक्र का हीरा, शनि का नीलम, राहु का गोमेद और केतु का लहसुनिया, और कहता है कि रत्न निर्दोष हो। बृहत् "
      "संहिता (अध्याय 80-83) और गरुड़ पुराण (अध्याय 68 से) रत्न की परख सिखाते हैं।")),
    (("How many ratti should I wear?", "कितने रत्ती का रत्न पहनना चाहिए?"),
     ("The common custom is about 1 ratti for every 10 to 12 kg of body weight, not below the gem's minimum (usually "
      "3 ratti; more for coral and gomed, much less for diamond). 1 ratti = 0.91 carat. A clean, well-coloured stone "
      "matters more than a heavy one.",
      "प्रचलित नियम है शरीर के हर 10 से 12 किलो पर लगभग 1 रत्ती, पर रत्न के न्यूनतम से कम नहीं (आमतौर पर 3 रत्ती; मूंगा और "
      "गोमेद में अधिक, हीरे में बहुत कम)। 1 रत्ती = 0.91 कैरेट। भारी से अधिक ज़रूरी है साफ़ और अच्छे रंग का रत्न।")),
]


def _photo(slug):
    """The gem's reference photo, when one has been added under static/img/gems/."""
    name = f"img/gems/{slug}.jpg"
    return name if finders.find(name) else None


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
    x, f = g.GEMS[planet], gf.FACTS[planet]
    w = f["weight"]
    return {"planet": planet, "planet_name": g.PLANET[planet][i], "name": x["name"][i], "slug": x["slug"],
            "upratna": x["upratna"][i], "metal": x["metal"][i], "finger": x["finger"][i], "day": x["day"][i],
            "mantra": x["mantra"], "daan": x["daan"][i], "check": x["check"][i], "colour": x["colour"][i],
            "sanskrit": f["sanskrit"], "origins": [o[i] for o in f["origins"]], "trade": f["colour"][i],
            "weight": (f"{w[0]}–{w[1]} " + ("रत्ती" if hindi else "ratti") + f" ({w[0] * 0.91:.1f}–{w[1] * 0.91:.1f} "
                       + ("कैरेट)" if hindi else "carat)")) if w else f["weight_note"][i],
            "wmin": w[0] if w else None, "wmax": w[1] if w else None,
            "photo": _photo(x["slug"]), "dates": _dates(planet, place, hindi) if place else []}


def _sign_rows(asc, hindi, place=None):
    i = 1 if hindi else 0
    res = g.for_lagna(asc)
    good = [dict(_gem_row(x["planet"], hindi, place), role=g.ROLE[x["role"]][i], houses=g.houses_text(x["houses"], hindi),
                 yogakaraka=x["yogakaraka"], mixed=x["mixed"]) for x in res["good"]]
    avoid = [dict(_gem_row(x["planet"], hindi), houses=g.houses_text(x["houses"], hindi)) for x in res["avoid"]]
    neutral = [_gem_row(p, hindi) for p in res["neutral"]]
    return good, avoid, neutral


def _place(request):
    c = cities.get((request.GET.get("city") or "").strip().lower())
    return c or cities.get(cities.DEFAULT)


def _common(request):
    hindi = _hindi(request)
    i = 1 if hindi else 0
    place = _place(request)
    return hindi, i, {"hindi": hindi, "labs": g.LABS, "place": place, "place_name": place["name"][i],
                      "city_choices": [(c["key"], c["name"][i]) for c in cities.CITIES if c.get("tz") == "Asia/Kolkata"],
                      "books": [(b[i], d[i]) for b, d in gf.BOOKS], "verse": gf.VERSE, "verse_meaning": gf.VERSE_MEANING[i],
                      "fakes": [x[i] for x in gf.FAKES], "vidhi": [x[i] for x in gf.VIDHI],
                      "upratna_note": gf.UPRATNA_NOTE[i], "weight_note": gf.WEIGHT_NOTE[i],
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
    ctx.update({"sign": {"slug": sign, "name": g.SIGNS[n][i], "en": g.SIGNS[n][0], "hi": g.SIGNS[n][1], "n": n},
                "good": good, "avoid": avoid, "neutral": neutral,
                "prev": g.SIGN_SLUGS[(n - 1) % 12], "next": g.SIGN_SLUGS[(n + 1) % 12],
                "prev_name": g.SIGNS[(n - 1) % 12][i], "next_name": g.SIGNS[(n + 1) % 12][i]})
    return render(request, "seo/rashi_ratna_sign.html", ctx)
