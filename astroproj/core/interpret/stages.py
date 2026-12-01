"""
Life-stage gate (docs/engine-upgrade-plan.md, phase 2).

Which question a topic answers depends on age and, when the customer gave it, the optional profile (marital status,
children, occupation). The profile never changes a calculation: it only picks the branch, and so the wording and the
age range in which a dasha window is worth printing. Blank or "prefer not to say" falls back to the age-based
branch, whose wording stays conditional ("if you are married ..."), so the reading never assumes a status from age.
"""
import json
from datetime import timedelta
from functools import lru_cache
from pathlib import Path

CONFIG = Path(__file__).resolve().parent / "config" / "life_stages.json"
YEAR = 365.25


@lru_cache(maxsize=1)
def config():
    return json.loads(CONFIG.read_text(encoding="utf-8"))


def stage(age):
    for s in config()["stages"]:
        if age < s["below"]:
            return s["key"]
    return config()["stages"][-1]["key"]


def branch(topic, age, profile=None):
    """The question branch for a topic, from age and the optional profile (blank values ignored)."""
    p = {k: v for k, v in (profile or {}).items() if v and v != "prefer_not"}
    if topic == "foreign":                                 # not age-gated: only where the customer lives
        return "abroad" if p.get("residence") == "abroad" else "default"
    t = config()["topics"].get(topic)
    if not t or age is None:
        return "default"
    if topic == "marriage":
        m = p.get("marital_status")
        if m in ("married", "remarried"):
            return "harmony"
        if m in ("engaged", "arranging"):                  # owner review 1 Dec 2026: the wedding is the question
            return m
        if m == "separated":                               # neither "harmony" nor "a new marriage" fits
            return "separated"
        if m in ("divorced", "widowed"):            # from 60, family harmony and companionship, not a new marriage
            return "family_harmony" if age >= t["blank_family_harmony_from_age"] else "companionship"
        if m == "single":
            return "first_marriage_single" if age >= t["blank_first_marriage_below_age"] else "first_marriage"
        if age >= t["blank_family_harmony_from_age"]:      # final review 5: no marriage window at 60+ unasked
            return "family_harmony"
        if age < 18:                                # a minor is not asked "if you are married ..."
            return "first_marriage"
        return "first_marriage_if" if age < t["blank_first_marriage_below_age"] else "harmony_if"
    if topic == "children":
        c, m = p.get("has_children"), p.get("marital_status")
        if c != "no" and age >= t["grandchildren_from_age"]:      # final review 5: children and grandchildren
            return "grandchildren"
        if c == "yes":
            return "welfare"
        if c == "no":
            if age > t["having_up_to_age"]:
                return "family"
            if m in ("single", "arranging", "engaged"):          # children are read as after the wedding
                return "after_marriage"
            if m in ("divorced", "widowed", "separated"):
                return "after_remarriage"
            return "having"
        return "having_if" if age <= t["blank_having_up_to_age"] else "welfare_if"
    if topic == "education":
        occ = p.get("occupation")
        if occ in ("student", "exam_prep") or age < 22:
            return "studies"
        if occ and occ != "other":            # working, at home, farming or retired: learning, not "studies"
            return "learning"
        return "studies" if age < t["studies_below_age"] else "learning"
    if topic == "business":
        if age >= t["manage_from_age"]:
            return "manage"
        return "owner" if p.get("occupation") == "business" else "default"     # already runs a business
    if topic == "rivals":
        return "default" if age < t["exams_below_age"] else "no_exams"
    if topic == "career":
        occ = p.get("occupation")
        if occ == "retired" or age >= t["legacy_from_age"]:
            return "legacy"
        if occ == "looking":
            return "job_search"
        if occ == "exam_prep":
            return "exam_prep"
        if occ == "student" or age < 18:
            return "first_job"
        return {"business": "own_business", "farming": "farming", "homemaker": "homemaker"}.get(occ, "job")
    return "default"


def age_range(topic, br):
    t = config()["topics"].get(topic)
    if t and br in t["branches"]:
        return tuple(t["branches"][br]["window_age"])
    return 0, config()["max_window_age"]


def gate(topic, br, windows, birth):
    """Keep the windows that start inside the branch's age range; a window that starts before the lower age but
    runs past it is clipped to start at that age. ``windows`` are dicts with "start" and "end" (naive datetimes)."""
    if not birth:
        return list(windows)
    lo, hi = age_range(topic, br)
    lo_date, hi_date = birth + timedelta(days=YEAR * lo), birth + timedelta(days=YEAR * hi)
    kept = []
    for w in windows:
        if w["end"] <= lo_date or w["start"] > hi_date:
            continue
        kept.append(dict(w, start=max(w["start"], lo_date)))
    return kept


def age_at(birth, when):
    return (when - birth).days / YEAR if birth and when else None
