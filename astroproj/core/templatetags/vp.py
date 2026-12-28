"""Template helpers for the Hindi site.

    {% load vp %}
    {{ tithi|t }}            panchang words (tithi, nakshatra, month, weekday, ritu, planets, signs) in Hindi on /hi/
    {{ pair|pick }}          an ("English", "Hindi") pair -> the one for the current language
    {% if hindi %}           hindi is True on /hi/ pages (from the context processor)
"""
from django import template
from django.utils.safestring import mark_safe
from django.utils.translation import get_language

from ..pdf import i18n
from ..utils.constants import DISHA_SHOOL_REMEDY_HI

register = template.Library()


@register.filter
def indexable_year(year):
    """{% if year|indexable_year %}: whether a year-based page is inside the indexed window (utils/seo_years.py)."""
    from ..utils.seo_years import indexable
    return indexable(year)

@register.filter
def indexable_day(d):
    """{% if day|indexable_day %}: whether a /panchang/date/<day>/ page is inside the indexed window (utils/seo_years.py)."""
    from ..utils.seo_years import indexable_day as ok
    return ok(d)


# Spellings the calculators use that the PDF tables do not cover
EXTRA_HI = {
    "Mesh": "मेष", "Mesha": "मेष", "Vrishabh": "वृषभ", "Vrishabha": "वृषभ", "Mithun": "मिथुन", "Mithuna": "मिथुन",
    "Kark": "कर्क", "Karka": "कर्क", "Simha": "सिंह", "Kanya": "कन्या", "Tula": "तुला", "Vrishchik": "वृश्चिक",
    "Vrishchika": "वृश्चिक", "Dhanu": "धनु", "Makar": "मकर", "Makara": "मकर", "Kumbh": "कुम्भ", "Kumbha": "कुम्भ",
    "Meen": "मीन", "Meena": "मीन",
    "North": "उत्तर", "South": "दक्षिण", "East": "पूर्व", "West": "पश्चिम", "Northeast": "ईशान (उत्तर-पूर्व)",
    "Northwest": "वायव्य (उत्तर-पश्चिम)", "Southeast": "आग्नेय (दक्षिण-पूर्व)", "Southwest": "नैऋत्य (दक्षिण-पश्चिम)",
    "Surya": "सूर्य", "Chandra": "चन्द्र", "Mangal": "मंगल", "Budh": "बुध", "Guru": "गुरु", "Shukra": "शुक्र",
    "Shani": "शनि", "Shoola": "शूल", "Variyana": "वरीयान",
    "January": "जनवरी", "February": "फ़रवरी", "March": "मार्च", "April": "अप्रैल", "May": "मई", "June": "जून",
    "July": "जुलाई", "August": "अगस्त", "September": "सितम्बर", "October": "अक्टूबर", "November": "नवम्बर",
    "December": "दिसम्बर",
}


def _lang():
    return "hi" if (get_language() or "").startswith("hi") else "en"


@register.filter
def t(value):
    """Panchang terms, planet, sign and nakshatra names in the current language."""
    if _lang() != "hi" or value in (None, ""):
        return value
    text = str(value)
    if text in EXTRA_HI:
        return EXTRA_HI[text]
    from ..utils import cities
    city_hi = next((c["name"][1] for c in cities.CITIES if text in (c["name"][0], c["query"])), None)
    if city_hi:
        return city_hi
    if text in DISHA_SHOOL_REMEDY_HI:
        return DISHA_SHOOL_REMEDY_HI[text]
    if "," in text:                     # lists such as "North, West"
        return ", ".join(t(x.strip()) for x in text.split(","))
    for en, (_, hi) in i18n.PLANETS.items():
        if text == en:
            return hi
    for en, hi in i18n.SIGNS:
        if text == en:
            return hi
    nak = i18n.nakshatra(text, "hi")
    if nak != text:
        return nak
    return i18n.terms(text, "hi")


@register.filter
def fest(value):
    """A festival name or category in the current language."""
    if _lang() != "hi" or not value:
        return value
    from ..utils.festival_names_hi import hindi_name
    return hindi_name(str(value))


@register.filter
def fnote(value):
    """A festival note or puja-muhurat label in the current language."""
    if _lang() != "hi" or not value:
        return value
    from ..utils.festival_text_hi import note_hi
    return note_hi(str(value))


@register.filter
def frule(value):
    """A festival's date rule ("Kartika Shukla 6 - sunset vyapini") in the current language."""
    if _lang() != "hi" or not value:
        return value
    from ..utils.festival_text_hi import rule_hi
    return rule_hi(str(value))


@register.filter
def pick(pair):
    """("English", "Hindi") -> the current language's text."""
    if isinstance(pair, (list, tuple)) and len(pair) >= 2:
        return pair[1] if _lang() == "hi" and pair[1] else pair[0]
    return pair


@register.filter
def span(end, start):
    """Length between two datetimes as "3 घण्टे 29 मिनट" / "3 h 29 min" (Django's timeuntil has no Hindi)."""
    try:
        mins = int(round((end - start).total_seconds() / 60))
    except (TypeError, AttributeError):
        return ""
    h, m = divmod(max(mins, 0), 60)
    if (get_language() or "").startswith("hi"):
        return " ".join(x for x in (f"{h} घण्टे" if h else "", f"{m} मिनट" if m or not h else "") if x)
    return " ".join(x for x in (f"{h} h" if h else "", f"{m} min" if m or not h else "") if x)


# One icon set for the whole site: single-colour line icons that take the text colour (currentColor), 24x24 grid,
# 1.8 stroke. Use {% icon "bell" %} instead of emoji, which render differently on every phone.
_ICONS = {
    "bell": '<path d="M6 16V11a6 6 0 0 1 12 0v5l1.5 2h-15Z"/><path d="M10 20a2 2 0 0 0 4 0"/>',
    "speaker": '<path d="M4 9.5h3.5L12 6v12l-4.5-3.5H4Z"/><path d="M15.5 9a4 4 0 0 1 0 6"/><path d="M18 6.5a7.5 7.5 0 0 1 0 11"/>',
    "text-size": '<path d="M3 18 7.5 7 12 18"/><path d="M4.8 14h5.4"/><path d="M13 18l3.5-8.5L20 18"/><path d="M14.3 15.2h4.4"/>',
    "calendar": '<rect x="3.5" y="5" width="17" height="15" rx="2"/><path d="M3.5 9.5h17M8 3v4M16 3v4"/>',
    "calendar-sync": '<rect x="3.5" y="5" width="17" height="15" rx="2"/><path d="M3.5 9.5h17M8 3v4M16 3v4"/>'
                     '<path d="M9 15.5a3 3 0 0 0 5.5 1M15 14.5a3 3 0 0 0-5.5-1"/>',
    "phone": '<rect x="7" y="2.5" width="10" height="19" rx="2"/><path d="M11 18.5h2"/>',
    "clock": '<circle cx="12" cy="13" r="7.5"/><path d="M12 9v4l2.5 2M5 4 3 6M19 4l2 2"/>',
    "close": '<path d="M6 6l12 12M18 6 6 18"/>',
    "download": '<path d="M12 4v11M7.5 10.5 12 15l4.5-4.5M5 19.5h14"/>',
    "check": '<path d="M5 12.5 10 17l9-10"/>',
    "info": '<circle cx="12" cy="12" r="8.5"/><path d="M12 11v5.5M12 7.8v.4"/>',
    "book": '<path d="M4 19V5.5A2.5 2.5 0 0 1 6.5 3H20v14H6.5A2.5 2.5 0 0 0 4 19.5 2.5 2.5 0 0 0 6.5 22H20v-5"/>',
    "shield": '<path d="M12 3 5 6v5c0 4.5 3 8 7 10 4-2 7-5.5 7-10V6Z"/><path d="m9 12 2 2 4-4"/>',
}


@register.simple_tag
def icon(name, size=20, label=""):
    from django.utils.html import escape
    body = _ICONS.get(name, "")
    a11y = f'role="img" aria-label="{escape(label)}"' if label else 'aria-hidden="true"'
    return mark_safe(f'<svg class="vp-ico" viewBox="0 0 24 24" width="{int(size)}" height="{int(size)}" fill="none" '
                     f'stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" '
                     f'{a11y}>{body}</svg>')


@register.filter
def em(text):
    """Escape, then turn *Book Title* into <em>Book Title</em> (book names are italic across the gem pages)."""
    import re
    from django.utils.html import escape
    return mark_safe(re.sub(r"\*([^*]+)\*", r"<em>\1</em>", escape(str(text))))
