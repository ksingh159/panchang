"""
Reconciliation of linked topics (docs/engine-upgrade-plan.md, phase 3).

Two linked judgements are never shown as two flat, conflicting ratings. When they differ, one combined verdict is
given with the reason for each side ("career strong because X; savings need care because Y").
"""
from .judge import weights


def _first(j, positive=True):
    """The strongest factor of a judgement in one direction, as an (en, hi) phrase, or None."""
    rows = [x for x in j["factors"] if (x["contribution"] > 0 if positive else x["contribution"] < 0)]
    return rows[0]["text"] if rows else None


def _reason(j):
    """The main reason for a judgement: its strongest factor in the direction of its score."""
    return _first(j, j["score"] >= 0) or _first(j, j["score"] < 0) or ("the chart is balanced here",
                                                                         "कुण्डली यहाँ सन्तुलित है")


def job_vs_business(job, business):
    """One combined verdict for 'job or your own work?', used by both the career and the business answers."""
    margin = weights()["reconcile"]["job_vs_business_margin"]
    diff = business["score"] - job["score"]
    good = ("strong", "good")
    jr, br = _reason(job), _reason(business)
    if job["label"] in good and business["label"] in good and abs(diff) < margin:
        verdict = "both"
        text = (f"Both paths are open: a job suits you because {jr[0]}, and your own work suits you because {br[0]}. "
                f"The dasha periods decide which phase favours which.",
                f"दोनों मार्ग खुले हैं: नौकरी अनुकूल है क्योंकि {jr[1]}, और अपना कार्य अनुकूल है क्योंकि {br[1]}। कौन-सा "
                f"चरण किसके अनुकूल है, यह दशाएँ तय करती हैं।")
    elif diff >= margin:
        verdict = "own"
        text = (f"Your own work or business suits you better than a job, because {br[0]}; "
                + (f"a job is less favoured, because {jr[0]}. " if job["score"] < 0.75 else
                   "a job is also workable and can be a useful first step. ") +
                "Independence suits you.",
                f"नौकरी से अधिक अपना कार्य या व्यापार अनुकूल है, क्योंकि {br[1]}; "
                + (f"नौकरी कम अनुकूल है, क्योंकि {jr[1]}। " if job["score"] < 0.75 else
                   "नौकरी भी सम्भव है और पहला कदम बन सकती है। ") + "स्वतन्त्रता आपके अनुकूल है।")
    elif diff <= -margin:
        verdict = "job"
        text = (f"A job suits you better as the main path, because {jr[0]}. "
                + (f"Your business ability is real too ({br[0]}), so use it inside a role with some independence or "
                   f"as a side venture rather than as your only income."
                   if business["label"] in good else
                   f"Running your own business is less favoured, because {br[0]}."),
                f"मुख्य मार्ग के रूप में नौकरी अधिक अनुकूल है, क्योंकि {jr[1]}। "
                + (f"आपकी व्यापारिक योग्यता भी वास्तविक है ({br[1]}), अतः इसे स्वतन्त्रता वाली भूमिका में या अतिरिक्त कार्य के "
                   f"रूप में उपयोग करें, एकमात्र आय के रूप में नहीं।" if business["label"] in good else
                   f"अपना व्यापार कम अनुकूल है, क्योंकि {br[1]}।"))
    else:
        verdict = "neither_clear"
        text = ("Neither a job nor your own business stands out strongly; steady work in a field you know, while you "
                "build skills, suits you best.",
                "न नौकरी न अपना व्यापार प्रबल रूप से उभरता है; जानकार क्षेत्र में निरन्तर कार्य करते हुए कौशल बढ़ाना सबसे "
                "अनुकूल है।")
    return {"pair": "job_vs_business", "verdict": verdict, "text": text, "job_score": job["score"],
            "business_score": business["score"]}


def career_vs_wealth(career, wealth):
    gap = weights()["reconcile"]["career_vs_wealth_gap"]
    d = career["score"] - wealth["score"]
    if abs(d) < gap:
        return None
    cr, wr = _reason(career), _reason(wealth)
    if d > 0:
        text = (f"Your career indications are stronger than your savings indications: work goes well because {cr[0]}, "
                f"but keeping money needs care because {wr[0]}. A fixed savings habit matters more for you than for "
                f"most.",
                f"आपके करियर के संकेत बचत के संकेतों से अधिक प्रबल हैं: काम अच्छा चलता है क्योंकि {cr[1]}, पर धन रोकने में "
                f"सावधानी चाहिए क्योंकि {wr[1]}। आपके लिए नियमित बचत की आदत विशेष महत्वपूर्ण है।")
    else:
        text = (f"Your money indications are stronger than your career indications: wealth is supported because "
                f"{wr[0]}, while work asks for more effort because {cr[0]}. Money may come from more than salary, "
                f"such as family, investments or gains.",
                f"आपके धन के संकेत करियर के संकेतों से अधिक प्रबल हैं: धन को सहारा है क्योंकि {wr[1]}, जबकि काम में अधिक "
                f"प्रयास चाहिए क्योंकि {cr[1]}। धन वेतन के अलावा परिवार, निवेश या लाभ से भी आ सकता है।")
    return {"pair": "career_vs_wealth", "text": text}


def marriage_vs_upapada(marriage):
    up = next((x for x in marriage["factors"] if x["key"] == "upapada_2nd"), None)
    if not up or up["value"] >= 0 or marriage["label"] not in ("strong", "good"):
        return None
    return {"pair": "marriage_vs_upapada",
            "text": ("The marriage promise itself is good, but the Upapada shows that keeping the marriage steady "
                     "needs patience and care over the years.",
                     "विवाह का वादा अच्छा है, पर उपपद दिखाता है कि वर्षों तक विवाह को स्थिर रखने में धैर्य और सावधानी "
                     "चाहिए।")}
