"""
Reconciliation of linked topics (docs/engine-upgrade-plan.md, phase 3, revised after the phase 3 review).

Two linked judgements are never shown as two flat, conflicting ratings. When they differ, one combined verdict is
given with the reason for each side. Review A1: a side's STRENGTH is explained only by its largest positive
contribution, its WEAKNESS only by its largest negative contribution; when the weaker side has no negative factor
the text says it "has fewer supporting signs" instead of inventing a reason. Every cited factor is recorded in
``cited`` with its contribution and role, so this can be tested.
"""
from .judge import weights


def _pick(j, role):
    """The factor that may be cited for a side's strength (largest positive) or weakness (largest negative)."""
    rows = [x for x in j["factors"] if (x["contribution"] > 0 if role == "strength" else x["contribution"] < 0)]
    if not rows:
        return None
    return max(rows, key=lambda x: x["contribution"]) if role == "strength" else min(rows, key=lambda x: x["contribution"])


def _cite(cited, side, j, role):
    f = _pick(j, role)
    if f:
        cited.append({"side": side, "key": f["key"], "contribution": f["contribution"], "role": role})
        return f["text"]
    return None


def job_vs_business(job, business):
    """One combined verdict for 'job or your own work?', used by both the career and the business answers."""
    margin = weights()["reconcile"]["job_vs_business_margin"]
    diff = business["score"] - job["score"]
    good = ("strong", "good")
    cited = []
    if job["label"] in good and business["label"] in good and abs(diff) < margin:
        verdict = "both"
        jr, br = _cite(cited, "job", job, "strength"), _cite(cited, "business", business, "strength")
        text = ("Both paths are open: " + (f"a job suits you because {jr[0]}, " if jr else "a job suits you, ") +
                (f"and your own work suits you because {br[0]}. " if br else "and so does your own work. ") +
                "The dasha periods decide which phase favours which.",
                "दोनों मार्ग खुले हैं: " + (f"नौकरी अनुकूल है क्योंकि {jr[1]}, " if jr else "नौकरी अनुकूल है, ") +
                (f"और अपना कार्य अनुकूल है क्योंकि {br[1]}। " if br else "और अपना कार्य भी। ") +
                "कौन-सा चरण किसके अनुकूल है, यह दशाएँ तय करती हैं।")
    elif diff >= margin:
        verdict = "own"
        br = _cite(cited, "business", business, "strength")
        jw = _cite(cited, "job", job, "weakness")
        text = ("Your own work or business suits you better than a job" + (f", because {br[0]}" if br else "") + "; "
                + (f"a job is less favoured, because {jw[0]}. " if jw else "a job has fewer supporting signs. ")
                + "Independence suits you.",
                "नौकरी से अधिक अपना कार्य या व्यापार अनुकूल है" + (f", क्योंकि {br[1]}" if br else "") + "; "
                + (f"नौकरी कम अनुकूल है, क्योंकि {jw[1]}। " if jw else "नौकरी के समर्थक संकेत कम हैं। ")
                + "स्वतन्त्रता आपके अनुकूल है।")
    elif diff <= -margin:
        verdict = "job"
        jr = _cite(cited, "job", job, "strength")
        lead = ("A job suits you better as the main path" + (f", because {jr[0]}. " if jr else ". "),
                "मुख्य मार्ग के रूप में नौकरी अधिक अनुकूल है" + (f", क्योंकि {jr[1]}। " if jr else "। "))
        if business["label"] in good:
            br = _cite(cited, "business", business, "strength")
            tail = ((f"Your business ability is real too ({br[0]}), so " if br else "Your business ability is real too, so ")
                    + "use it inside a role with some independence or as a side venture rather than as your only income.",
                    (f"आपकी व्यापारिक योग्यता भी वास्तविक है ({br[1]}), अतः " if br else "आपकी व्यापारिक योग्यता भी वास्तविक है, अतः ")
                    + "इसे स्वतन्त्रता वाली भूमिका में या अतिरिक्त कार्य के रूप में उपयोग करें, एकमात्र आय के रूप में नहीं।")
        else:
            bw = _cite(cited, "business", business, "weakness")
            tail = ((f"Running your own business is less favoured, because {bw[0]}." if bw else
                     "Running your own business has fewer supporting signs."),
                    (f"अपना व्यापार कम अनुकूल है, क्योंकि {bw[1]}।" if bw else "अपने व्यापार के समर्थक संकेत कम हैं।"))
        text = (lead[0] + tail[0], lead[1] + tail[1])
    else:
        verdict = "neither_clear"
        text = ("Neither a job nor your own business stands out strongly; steady work in a field you know, while you "
                "build skills, suits you best.",
                "न नौकरी न अपना व्यापार प्रबल रूप से उभरता है; जानकार क्षेत्र में निरन्तर कार्य करते हुए कौशल बढ़ाना सबसे "
                "अनुकूल है।")
    return {"pair": "job_vs_business", "verdict": verdict, "text": text, "job_score": job["score"],
            "business_score": business["score"], "cited": cited}


def career_vs_wealth(career, wealth):
    gap = weights()["reconcile"]["career_vs_wealth_gap"]
    d = career["score"] - wealth["score"]
    if abs(d) < gap:
        return None
    cited = []
    if d > 0:
        cs = _cite(cited, "career", career, "strength")
        ww = _cite(cited, "wealth", wealth, "weakness")
        text = ("Your career indications are stronger than your savings indications: "
                + (f"work goes well because {cs[0]}, " if cs else "work is better supported, ")
                + (f"but keeping money needs care because {ww[0]}. " if ww else
                   "while savings have fewer supporting signs. ")
                + "A fixed savings habit matters more for you than for most.",
                "आपके करियर के संकेत बचत के संकेतों से अधिक प्रबल हैं: "
                + (f"काम अच्छा चलता है क्योंकि {cs[1]}, " if cs else "काम को अधिक सहारा है, ")
                + (f"पर धन रोकने में सावधानी चाहिए क्योंकि {ww[1]}। " if ww else "जबकि बचत के समर्थक संकेत कम हैं। ")
                + "आपके लिए नियमित बचत की आदत विशेष महत्वपूर्ण है।")
    else:
        ws = _cite(cited, "wealth", wealth, "strength")
        cw = _cite(cited, "career", career, "weakness")
        text = ("Your money indications are stronger than your career indications: "
                + (f"wealth is supported because {ws[0]}, " if ws else "wealth is better supported, ")
                + (f"while work asks for more effort because {cw[0]}. " if cw else
                   "while work has fewer supporting signs. ")
                + "Money may come from more than salary, such as family, investments or gains.",
                "आपके धन के संकेत करियर के संकेतों से अधिक प्रबल हैं: "
                + (f"धन को सहारा है क्योंकि {ws[1]}, " if ws else "धन को अधिक सहारा है, ")
                + (f"जबकि काम में अधिक प्रयास चाहिए क्योंकि {cw[1]}। " if cw else "जबकि काम के समर्थक संकेत कम हैं। ")
                + "धन वेतन के अलावा परिवार, निवेश या लाभ से भी आ सकता है।")
    return {"pair": "career_vs_wealth", "text": text, "cited": cited}


def marriage_vs_upapada(marriage):
    up = next((x for x in marriage["factors"] if x["key"] == "upapada_2nd"), None)
    if not up or up["value"] >= 0 or marriage["label"] not in ("strong", "good"):
        return None
    return {"pair": "marriage_vs_upapada",
            "cited": [{"side": "marriage", "key": "upapada_2nd", "contribution": up["contribution"], "role": "weakness"}],
            "text": ("The marriage promise itself is good, but the Upapada shows that keeping the marriage steady "
                     "needs patience and care over the years.",
                     "विवाह का वादा अच्छा है, पर उपपद दिखाता है कि वर्षों तक विवाह को स्थिर रखने में धैर्य और सावधानी "
                     "चाहिए।")}
