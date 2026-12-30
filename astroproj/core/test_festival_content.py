"""Bilingual festival content, routing and calculated-year regression checks."""

import json
import re
from datetime import date
from pathlib import Path
from unittest.mock import patch

from django.test import SimpleTestCase, TestCase
from django.urls import reverse
from django.utils import translation

from scripts.audit_festival_articles import source_slugs
from core.utils import festival_about as about
from core.utils import festival_calculations as festivals


DATED_FESTIVALS = (
    'gangaur',
    'gudi-padwa',
    'ugadi',
    'shani-jayanti',
    'sheetala-ashtami',
    'sakat-chauth',
    'onam',
    'radha-ashtami',
    'varalakshmi-vrat',
    'vishwakarma-puja',
    'dattatreya-jayanti',
)


class FestivalArticleTests(SimpleTestCase):
    def test_every_registry_slug_has_both_rendered_articles_and_existing_images(self):
        root = Path(__file__).resolve().parents[1]
        for slug in source_slugs():
            for hindi in (False, True):
                with self.subTest(slug=slug, hindi=hindi):
                    html = about.body_html(slug, hindi)
                    self.assertTrue(html and len(html) > 500)
                    self.assertIn("<h2>", html)
                    if '![' in (about._BODY_DIR / (slug + ('.hi.md' if hindi else '.md'))).read_text(encoding='utf8'):
                        self.assertIn("<img", html)
                    for image in re.findall(r'src="(/static/images/festivals/[^"]+)"', html):
                        self.assertTrue((root / image.removeprefix("/")).is_file(), image)


class FestivalPageTests(TestCase):
    def test_all_calculated_slugs_have_bilingual_pages_in_adhik_and_regular_years(self):
        pages = {}
        for year in (2026, 2027):
            pages[year] = {row["slug"] for row in festivals.get_festivals_for_year(year) + festivals.get_pilgrimage_windows_for_year(year)}
        self.assertEqual(pages[2026] | pages[2027], source_slugs())
        self.assertIn("adhik-maas", pages[2026])
        self.assertNotIn("adhik-maas", pages[2027])
        for slug in sorted(source_slugs()):
            year = 2026 if slug in pages[2026] else 2027
            for language in ("en", "hi"):
                with self.subTest(slug=slug, language=language):
                    with translation.override(language):
                        url = reverse("festival_detail", args=[year, slug])
                        response = self.client.get(url)
                    self.assertEqual(response.status_code, 200)
                    self.assertTrue(response.context["about_body"])
                    if slug in DATED_FESTIVALS:
                        self.assertTemplateUsed(response, "seo/festival_detail.html")
                        self.assertTrue(response.context["other_years"])
                        self.assertTrue(response.context["related"])
                        if slug == "onam":
                            self.assertTrue(response.context["festival"]["details"]["star_start"])
                        else:
                            self.assertTrue(response.context["puja"]["windows"], slug)
                    self.assertContains(response, 'application/ld+json')
                    html = response.content.decode("utf-8")
                    self.assertIn(f'rel="canonical" href="{response.context["SITE_URL"]}{url}"', html)
                    self.assertIn('hreflang="en"', html)
                    self.assertIn('hreflang="hi"', html)
                    self.assertIn('hreflang="x-default"', html)
                    scripts = [json.loads(item) for item in re.findall(
                        r'<script[^>]+type="application/ld\+json"[^>]*>(.*?)</script>', html, re.S)]
                    types = {item.get("@type") for item in scripts}
                    self.assertIn("FAQPage", types)
                    self.assertIn("BreadcrumbList", types)
                    self.assertContains(response, response.context['about_body'], html=False)

    def test_adhik_ekadashi_pages_exist_only_when_calculated(self):
        for slug in ("padmini-ekadashi", "parama-ekadashi"):
            self.assertTrue(festivals.get_festival_by_slug(slug, 2026))
            self.assertFalse(festivals.get_festival_by_slug(slug, 2027))

    def test_rare_festival_next_links_find_a_later_adhik_year(self):
        with patch("core.utils.aaj_panchang.today_ist", return_value=date(2027, 1, 1)):
            for slug in ("padmini-ekadashi", "parama-ekadashi"):
                response = self.client.get(reverse("festival_next", args=[slug]))
                self.assertEqual(response.status_code, 302)
                self.assertRegex(response["Location"], rf"/festivals/20\d{{2}}/{slug}/$")

    def test_rendered_calendar_routes(self):
        for language in ('en', 'hi'):
            with translation.override(language):
                for year in (2026, 2027):
                    calendar = self.client.get(reverse('festival_year', args=[year]))
                    self.assertEqual(calendar.status_code, 200)
                    for event in calendar.context['events']:
                        if event.get('url_name') or event.get('no_page'):
                            continue
                        url = reverse('festival_detail', args=[event['date'].year, event['slug']])
                        self.assertContains(calendar, 'href=' + chr(34) + url + chr(34))
                    for event in festivals.get_pilgrimage_windows_for_year(year):
                        url = reverse('festival_detail', args=[year, event['slug']])
                        response = self.client.get(url)
                        self.assertEqual(response.status_code, 200)
                        self.assertTrue(response.context['about_body'])
                with patch("core.utils.aaj_panchang.today_ist", return_value=date(2027, 1, 1)):
                    for slug in DATED_FESTIVALS:
                        response = self.client.get(reverse("festival_next", args=[slug]))
                        self.assertRedirects(response, reverse("festival_detail", args=[2027, slug]),
                                             fetch_redirect_response=False)

    def test_regional_dates(self):
        for year, expected in ((2024, (9, 15)), (2031, (8, 30)), (2032, (8, 20))):
            self.assertEqual(festivals._onam_observance(year)[0], date(year, *expected))
        for year in (2026, 2027):
            rows = festivals.get_festivals_for_year(year)
            for slug in DATED_FESTIVALS:
                dates = [row['date'] for row in rows if row['slug'] == slug]
                self.assertEqual(len(dates), 1, (year, slug))
            self.assertEqual(next(row['date'] for row in rows if row['slug'] == 'varalakshmi-vrat').weekday(), 4)
