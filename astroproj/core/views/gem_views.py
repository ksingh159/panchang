# core/views/gem_views.py
"""Gemstone pages: /rashi-ratna/ (the chart and buying guide) and /rashi-ratna/<sign>/ (one Lagna or Moon sign)."""
from django.http import Http404
from django.shortcuts import render

from ..utils import gemstones as g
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
    (("Do gemstones really work?", "क्या रत्न सच में असर करते हैं?"),
     ("There is no scientific study showing that a gemstone changes events. In Jyotish a stone is a supporting remedy; "
      "the classical texts lay more weight on mantra, daan and conduct. We say this plainly so that nobody spends money "
      "under pressure.",
      "ऐसा कोई वैज्ञानिक अध्ययन नहीं है जो दिखाए कि रत्न से घटनाएँ बदलती हैं। ज्योतिष में रत्न एक सहायक उपाय है; शास्त्र मंत्र, "
      "दान और आचरण पर अधिक ज़ोर देते हैं। हम यह साफ़ इसलिए कहते हैं ताकि कोई दबाव में पैसा खर्च न करे।")),
]


def _gem_row(planet, hindi):
    i = 1 if hindi else 0
    x = g.GEMS[planet]
    return {"planet": planet, "planet_name": g.PLANET[planet][i], "name": x["name"][i], "slug": x["slug"],
            "upratna": x["upratna"][i], "metal": x["metal"][i], "finger": x["finger"][i], "day": x["day"][i],
            "mantra": x["mantra"], "daan": x["daan"][i], "check": x["check"][i], "colour": x["colour"][i],
            "buy": g.buy_links(planet)}


def _sign_rows(asc, hindi):
    i = 1 if hindi else 0
    res = g.for_lagna(asc)
    good = [dict(_gem_row(x["planet"], hindi), role=g.ROLE[x["role"]][i], houses=g.houses_text(x["houses"], hindi),
                 yogakaraka=x["yogakaraka"], mixed=x["mixed"]) for x in res["good"]]
    avoid = [dict(_gem_row(x["planet"], hindi), houses=g.houses_text(x["houses"], hindi)) for x in res["avoid"]]
    neutral = [_gem_row(p, hindi) for p in res["neutral"]]
    return good, avoid, neutral


def _common(request):
    hindi = _hindi(request)
    i = 1 if hindi else 0
    return hindi, i, {"hindi": hindi, "labs": g.LABS, "partners": g.has_partners(),
                      "signs": [{"slug": s, "name": g.SIGNS[n][i], "n": n} for n, s in enumerate(g.SIGN_SLUGS)]}


def rashi_ratna(request):
    hindi, i, ctx = _common(request)
    table = []
    for n, slug in enumerate(g.SIGN_SLUGS):
        good, avoid, _ = _sign_rows(n, hindi)
        table.append({"slug": slug, "name": g.SIGNS[n][i], "good": good, "avoid": avoid})
    ctx.update({"table": table, "gems": [_gem_row(p, hindi) for p in g.ORDER],
                "faq": [(q[i], a[i]) for q, a in FAQ]})
    return render(request, "seo/rashi_ratna.html", ctx)


def rashi_ratna_sign(request, sign):
    if sign not in g.SIGN_SLUGS:
        raise Http404("Unknown sign")
    hindi, i, ctx = _common(request)
    n = g.SIGN_SLUGS.index(sign)
    good, avoid, neutral = _sign_rows(n, hindi)
    ctx.update({"sign": {"slug": sign, "name": g.SIGNS[n][i], "en": g.SIGNS[n][0], "hi": g.SIGNS[n][1], "n": n},
                "good": good, "avoid": avoid, "neutral": neutral,
                "prev": g.SIGN_SLUGS[(n - 1) % 12], "next": g.SIGN_SLUGS[(n + 1) % 12],
                "prev_name": g.SIGNS[(n - 1) % 12][i], "next_name": g.SIGNS[(n + 1) % 12][i]})
    return render(request, "seo/rashi_ratna_sign.html", ctx)
