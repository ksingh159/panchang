"""
The customer's own priorities (owner review, 1 Dec 2026).

On the birth-details form the customer may tick up to three concerns (Kundali.CONCERN_CHOICES) and type one
question. The concerns put their questions first in the Top 10; the question is matched to the closest concern by
keywords (English, Hindi and Hinglish) and answered on the report's first page with the full answers of that area.
Nothing here changes a calculation: it only chooses which of the engine's own answers come first.
"""
import re

# concern -> the question ids (life_questions / questions.json) that answer it, most direct first
CONCERN_QIDS = {
    "marriage": ["marriage.when", "marriage.pace", "marriage.love", "marriage.life"],
    "married_life": ["marriage.life", "marriage.strain", "marriage.when"],
    "children": ["children.when", "children.head", "children.delay"],
    "career": ["career.when", "career.promo", "career.fields", "career.stable"],
    "job_change": ["career.jobs", "career.stable", "career.when"],
    "govt_job": ["career.exams", "career.when", "career.sector", "rivals.exams"],
    "business": ["business.when", "business.suit", "business.partner", "business.loss"],
    "money": ["wealth.when", "wealth.accum", "wealth.income", "wealth.spend"],
    "property": ["property.when", "property.own", "property.inherit", "property.disputes"],
    "health": ["health.vitality", "health.care", "health.constitution"],
    "abroad": ["foreign.settle", "foreign.work", "foreign.travel", "career.abroad"],
    "education": ["education.when", "education.higher", "education.aptitude", "education.fields"],
    "disputes": ["rivals.case_when", "rivals.settle", "rivals.case_area.property", "rivals.case_area.family",
                 "rivals.case_area.money", "rivals.case_area.job", "rivals.case_area.other", "rivals.disputes",
                 "rivals.overcome", "property.disputes"],
    "family": ["children.family", "children.parents", "children.duties"],
}
TOPIC_OF = {"marriage": "marriage", "married_life": "marriage", "children": "children", "career": "career",
            "job_change": "career", "govt_job": "career", "business": "business", "money": "wealth",
            "property": "property", "health": "health", "abroad": "foreign", "education": "education",
            "disputes": "rivals", "family": "children"}

# Word starts (lower case); a trailing "$" means the whole word only. Hindi in Devanagari, and Hinglish as people type it.
KEYWORDS = {
    "marriage": ["marriage", "marry", "get married", "be married", "married", "wedding", "shaadi", "shadi", "vivah", "vivaah", "rishta", "rishte", "spouse",
                 "life partner", "match", "manglik", "विवाह", "शादी", "रिश्ता", "रिश्ते", "जीवनसाथी", "मांगलिक"],
    "married_life": ["married life", "husband", "wife", "pati", "patni", "divorce", "talaq", "separation",
                     "in-laws", "sasural", "quarrel", "jhagda", "दाम्पत्य", "पति", "पत्नी", "तलाक", "ससुराल", "झगड़ा"],
    "children": ["child", "children", "baby", "kid", "son", "daughter", "pregnan", "conceive", "santan", "santaan",
                 "bachch", "beta", "beti", "putra", "सन्तान", "संतान", "बच्च", "बेटा", "बेटी", "पुत्र", "गर्भ"],
    "govt_job": ["government", "govt", "sarkari", "upsc", "ias", "ssc", "psc", "bank po", "railway", "police",
                 "army", "selection", "सरकारी", "परीक्षा", "चयन"],
    "job_change": ["job", "naukri", "naukari", "switch", "new job", "job change", "resign", "नौकरी", "नयी नौकरी"],
    "career": ["career", "promotion", "growth", "salary", "increment", "boss", "office", "transfer", "करियर",
               "पदोन्नति", "तरक्की", "प्रमोशन", "तबादला"],
    "business": ["business", "shop", "dukan", "startup", "vyapar", "vyapaar", "partnership", "factory", "trade",
                 "व्यापार", "व्यवसाय", "दुकान", "धंधा"],
    "money": ["money", "paisa", "paise", "dhan", "wealth", "income", "loan", "debt", "karz", "karj", "savings",
              "rich", "financ", "investment", "earning", "धन", "पैसा", "पैसे", "कर्ज", "क़र्ज़", "आय", "आमदनी"],
    "property": ["house", "home", "flat", "land", "zameen", "jameen", "property", "ghar", "makaan", "makan", "plot",
                 "घर", "मकान", "ज़मीन", "जमीन", "सम्पत्ति", "संपत्ति", "प्लॉट"],
    "health": ["health", "disease", "illness", "ill$", "bimari", "beemari", "sehat", "surgery", "operation",
               "स्वास्थ्य", "बीमारी", "रोग", "सेहत"],
    "abroad": ["abroad", "foreign", "videsh", "visa", "usa", "america", "canada", "uk$", "london", "australia",
               "dubai", "germany", "settle", "pr ", "green card", "विदेश", "वीज़ा", "वीजा"],
    "education": ["study", "studies", "college", "admission", "degree", "padhai", "padai", "neet", "jee", "mba",
                  "phd", "board exam", "result", "पढ़ाई", "पढाई", "शिक्षा", "कॉलेज", "दाखिला"],
    "disputes": ["court", "case", "legal", "dispute", "enemy", "enemies", "rival", "litigation", "mukadma",
                 "mukadama", "kanooni", "kachehri", "kachahri", "vivad", "vivaad", "fir$", "police", "bail",
                 "hearing", "lawyer", "vakil", "judge", "maintenance", "alimony", "partition", "batwara",
                 "bantwara", "kabza", "qabza", "settlement", "कोर्ट", "मुकदमा", "मुक़दमा", "विवाद", "शत्रु", "दुश्मन",
                 "कचहरी", "वकील", "बँटवारा", "बंटवारा", "कब्ज़ा", "कब्जा", "केस"],
    "family": ["father", "mother", "parents", "family", "brother", "sister", "maa", "papa", "pita", "mata",
               "bhai", "behen", "परिवार", "माता", "पिता", "माँ", "भाई", "बहन"],
}


# A government job is also a job: its words win a tie with the general job and career words.
SPECIFIC = {"govt_job": 2, "disputes": 2}      # "zameen ka case" is a dispute first, property second


def _norm(text):
    return " " + re.sub(r"[^\wऀ-ॿ\- ]+", " ", (text or "").lower()) + " "


def match(question, picked=()):
    """The concern the question is about, or None. Ties go to a concern the customer also ticked, then to the
    order of KEYWORDS. "married life" beats "marriage" when both phrases are present."""
    text = _norm(question)
    if not text.strip():
        return None
    scores = {}
    for concern, words in KEYWORDS.items():
        n = 0
        for w in words:
            if re.search(r"[ऀ-ॿ]", w):
                n += text.count(w)
            elif w.endswith("$"):            # a short word that must stand alone ("fir", not "first")
                n += bool(re.search(r"(?<![\w])" + re.escape(w[:-1]) + r"(?![\w])", text))
            elif re.search(r"(?<![\w])" + re.escape(w), text):
                n += len(w.split())          # a phrase ("married life") outweighs a single word ("married")
        if n:
            scores[concern] = n * SPECIFIC.get(concern, 1)
    if not scores:
        return None
    order = list(KEYWORDS)
    return max(scores, key=lambda c: (scores[c], c in picked, -order.index(c)))


PER_CONCERN = 2        # Top 10 answers given to each chosen concern (3 concerns leave 4 for the age order)


def answers_for(life, concern, n=3):
    """The engine's own full answers for a concern: [{"qid", "q", "a"}], at most n, most direct first."""
    if not concern:
        return []
    by = {q.get("qid"): q for t in life["topics"] for q in t["qa"] if q.get("qid")}
    picks = [by[qid] for qid in CONCERN_QIDS.get(concern, []) if qid in by]
    if not picks:          # this stage of life has none of those questions: the area's own answers instead
        topic = next((t for t in life["topics"] if t["key"] == TOPIC_OF.get(concern)), None)
        picks = [q for q in (topic or {}).get("qa", []) if q.get("qid")]
    return [{"qid": q["qid"], "q": q["q"], "a": q.get("para") or q["a"]} for q in picks[:n]]


def topic_title(life, concern):
    key = TOPIC_OF.get(concern)
    return next((t["title"] for t in life["topics"] if t["key"] == key), None)


def your_question(life, question, picked=()):
    """{"text", "concern", "title", "answers"} for the report's first page, or None without a question."""
    question = (question or "").strip()
    if not question:
        return None
    concern = match(question, picked)
    return {"text": question, "concern": concern, "title": topic_title(life, concern),
            "answers": answers_for(life, concern)}


DISPUTE_KIND_OF = {"property": "property", "married_life": "family", "family": "family", "money": "money",
                   "business": "money", "job_change": "job", "career": "job", "govt_job": "job"}


# words of a customer asking when a case will end: they get "when can it be brought to a close?" (owner, 1 Dec)
CLOSE_WORDS = ("khatam", "khatm", "khtm", "khtam", "khatma", "samapt", "nipat", "niptara", "nipta", "faisla",
               "faislaa", "fesla", "decide", "decision", "verdict", "judgement", "judgment", "end$", "ends$",
               "ending$", "over$", "finish", "close$", "closed$", "closure", "resolve", "resolution", "settle",
               "kab tak", "how long", "sulajh", "suljh", "sulaj", "सुलझ", "छुटकारा", "खत्म", "ख़त्म", "खतम",
               "समाप्त", "निपट", "फैसला", "फ़ैसला", "निर्णय", "कब तक", "अंत")


def asks_close(question):
    """True when the question asks when a case or dispute will end ("Zameen ka case kab khatam hoga?")."""
    text = _norm(question)
    for w in CLOSE_WORDS:
        if re.search(r"[\u0900-\u097f]", w):
            if w in text:
                return True
        elif re.search(r"(?<![\w])" + re.escape(w.rstrip("$")) + (r"(?![\w])" if w.endswith("$") else ""), text):
            return True
    return False


def dispute_kind(question):
    """For a question about a dispute: what it is about (Kundali.DISPUTE_CHOICES), from the other areas it names."""
    text = _norm(question)
    best, best_n = "other", 0
    for concern, kind in DISPUTE_KIND_OF.items():
        n = sum(1 for w in KEYWORDS[concern] if not w.endswith("$") and
                (text.count(w) if re.search(r"[\u0900-\u097f]", w) else
                 bool(re.search(r"(?<![\w])" + re.escape(w), text))))
        if n > best_n:
            best, best_n = kind, n
    return best
