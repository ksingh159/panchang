from datetime import date

from django.test import TestCase

from core.utils import festival_calculations as fc
from core.utils import panchang_store as ps


# Dates published by Kashi (Varanasi) panchangs / Kashi Vidvat Parishad.
# Each entry was a case where naive rules disagree, so keep them pinned.
VERIFIED = {
    2024: {
        "maha-shivaratri": date(2024, 3, 8),
        "holika-dahan": date(2024, 3, 24),
        "holi": date(2024, 3, 25),            # penumbral eclipse on 25th does not shift Holi
        "raksha-bandhan": date(2024, 8, 19),
        "krishna-janmashtami": date(2024, 8, 26),
        "diwali": date(2024, 10, 31),         # Kashi Vidvat Parishad decision
        "govardhan-puja": date(2024, 11, 2),
        "bhai-dooj": date(2024, 11, 3),
    },
    2025: {
        "makar-sankranti": date(2025, 1, 14),
        "mauni-amavasya": date(2025, 1, 29),
        "vasant-panchami": date(2025, 2, 2),
        "maha-shivaratri": date(2025, 2, 26),
        "holika-dahan": date(2025, 3, 13),
        "holi": date(2025, 3, 14),
        "rama-navami": date(2025, 4, 6),
        "akshaya-tritiya": date(2025, 4, 30),
        "ganga-dussehra": date(2025, 6, 5),
        "nirjala-ekadashi": date(2025, 6, 6),
        "guru-purnima": date(2025, 7, 10),
        "raksha-bandhan": date(2025, 8, 9),   # Bhadra over Aparahna on the 8th
        "ganesh-chaturthi": date(2025, 8, 27),
        "vijaya-dashami": date(2025, 10, 2),
        "dhanteras": date(2025, 10, 18),
        "diwali": date(2025, 10, 20),
        "bhai-dooj": date(2025, 10, 23),
        "chhath-puja-sandhya-arghya": date(2025, 10, 27),
        "devutthana-ekadashi": date(2025, 11, 1),  # kshaya Dwadashi -> Smarta fast a day earlier
        "kalabhairav-jayanti": date(2025, 11, 12),
    },
    2026: {
        "maha-shivaratri": date(2026, 2, 15),
        "holika-dahan": date(2026, 3, 2),     # Bhadra-puchha night of 2nd
        "holi": date(2026, 3, 4),             # Chandra grahan on 3rd
        "diwali": date(2026, 11, 8),
        "govardhan-puja": date(2026, 11, 10),
        "bhai-dooj": date(2026, 11, 11),
    },
}


class FestivalRegressionTests(TestCase):
    def test_verified_dates(self):
        for year, expected in VERIFIED.items():
            got = {}
            for f in fc.compute_festivals(year):
                got.setdefault(f["slug"], f["date"])
            for slug, d in expected.items():
                with self.subTest(year=year, slug=slug):
                    self.assertEqual(got.get(slug), d)


class PanchangStoreTests(TestCase):
    def test_adhik_maas_2026(self):
        rows = ps.find_events("amanta_masa", date(2026, 1, 1), date(2026, 12, 31), adhik=True)
        self.assertEqual([r.name for r in rows], ["Jyeshtha"])

    def test_year_computed_once(self):
        self.assertTrue(ps.ensure_year(2031))
        self.assertFalse(ps.ensure_year(2031))
        n = ps.find_events("tithi", date(2031, 1, 1), date(2031, 12, 31), name="Ekadashi")
        self.assertTrue(24 <= len(n) <= 27)


class MatchmakingTests(TestCase):
    def setUp(self):
        from django.contrib.auth.models import User
        from core.models import City
        City.objects.create(geoname_id=1253405, name="Varanasi", ascii_name="Varanasi", search_name="varanasi",
                            state="Uttar Pradesh", country="India", country_code="IN", latitude=25.3176,
                            longitude=82.9739, timezone="Asia/Kolkata", population=1164404, slug="varanasi",
                            aliases="|banaras|benares|kashi|")
        self.user = User.objects.create_user("m", "m@example.com", "pw-12345!")
        self.client.force_login(self.user)

    def test_moola_partner_and_remedies(self):
        import json
        payload = {
            # 1990-01-24 06:00 IST -> Moon in Moola (the nakshatra that used to crash milan)
            "person1_name": "A", "person1_birth_date": "1990-01-24", "person1_birth_time": "06:00",
            "person1_birth_place": "Banaras",
            "person2_name": "B", "person2_birth_date": "1992-05-10", "person2_birth_time": "14:30",
            "person2_birth_place": "Varanasi, Uttar Pradesh, India",
        }
        r = self.client.post("/compatibility/calculate/", data=json.dumps(payload), content_type="application/json")
        data = r.json()
        self.assertTrue(data["success"], data.get("error"))
        self.assertEqual(data["person1"]["nakshatra"], "Mula")
        for key in ("gana", "yoni", "rajju", "vedha", "mahendra", "stree_dirgha", "individual"):
            self.assertIn(key, data["doshas"])

    def test_bhakoot_navpancham_is_zero(self):
        from core.utils.kundali_milan import calculate_bhakoot
        self.assertEqual(calculate_bhakoot("Dhanu", "Mesh")["score"], 0)   # 5/9
        self.assertEqual(calculate_bhakoot("Mesh", "Mesh")["score"], 7)    # 1/1
        self.assertEqual(calculate_bhakoot("Mesh", "Tula")["score"], 7)    # 7/7
        self.assertEqual(calculate_bhakoot("Mesh", "Kanya")["score"], 0)   # 6/8


class FestivalCalendarTests(TestCase):
    def test_every_event_belongs_to_its_year(self):
        for f in fc.compute_festivals(2026):
            with self.subTest(slug=f["slug"]):
                self.assertEqual(f["date"].year, 2026)

    def test_kharmas_listed_under_january_not_december(self):
        months = {m["name"]: m["items"] for m in self.client.get("/festivals/2026/").context["months"]}
        self.assertTrue(all(e["date"].year == 2026 for e in months["December"]))
        carried = [e for e in months["January"] if e["slug"] == "kharmas"]
        self.assertEqual(carried[0]["date"].year, 2025)

    def test_kharmas_page_gives_times_panchang_and_reading_text(self):
        res = self.client.get("/festivals/2027/kharmas/")
        self.assertContains(res, "Monday, 15 March 2027, 06:44 IST")     # Sun enters Meena
        self.assertContains(res, "still running as 2027 opens")         # the Dec 2026 Kharmas
        self.assertContains(res, "Panchang of the day (Varanasi)")
        self.assertContains(res, "/panchang/date/2027-03-15/")
        self.assertContains(res, "Why is it called Kharmas?")
        self.assertContains(res, "/shubh-muhurat/vivah/2027/")
        hi = self.client.get("/hi/festivals/2027/kharmas/").content.decode()
        self.assertIn("खरमास क्या है?", hi)
        self.assertNotIn("What is Kharmas?", hi)
        self.assertNotIn("until ", hi)

    def test_every_festival_page_shows_the_days_panchang(self):
        res = self.client.get("/festivals/2026/diwali/")
        self.assertContains(res, "Panchang of the day (Varanasi)")
        self.assertContains(res, "Full panchang for this day")

    def test_current_year_opens_at_current_month(self):
        from unittest.mock import patch
        from datetime import datetime
        import pytz
        now = pytz.utc.localize(datetime(2026, 10, 31, 6))
        with patch("core.views.astro_views.timezone") as clock:
            clock.now.return_value = now
            names = [m["name"] for m in self.client.get("/festivals/2026/").context["months"]]
        self.assertEqual(names[:4], ["October", "November", "December", "January"])
        self.assertEqual(names[-1], "September")


class PanchangMonthTests(TestCase):
    def test_lunar_month_is_not_the_solar_month(self):
        from datetime import datetime
        from core.utils.astro_calculations import lunar_month_names
        self.assertEqual(lunar_month_names(datetime(2026, 10, 31, 6)), ("Ashwina", "Kartika"))
        self.assertEqual(lunar_month_names(datetime(2026, 3, 10, 6)), ("Phalguna", "Chaitra"))


class GrahanTests(TestCase):
    def test_catalogue(self):
        from core.utils import grahan as gr
        got = {e["slug"]: e["subtype"] for e in gr.eclipses_in_year(2026)}
        self.assertEqual(got, {"2026-02-17-surya-grahan": "Annular", "2026-03-03-chandra-grahan": "Total",
                               "2026-08-12-surya-grahan": "Total", "2026-08-28-chandra-grahan": "Partial"})

    def test_sutak_only_where_visible(self):
        from core.utils import grahan as gr
        delhi = (28.61, 77.21, "Asia/Kolkata")
        holi = gr.local_view(gr.find("2026-03-03-chandra-grahan"), *delhi)
        self.assertTrue(holi["sutak_applies"])
        self.assertEqual(holi["sutak_hours"], 9)
        self.assertEqual((holi["sparsha"] - holi["sutak_start"]).total_seconds(), 9 * 3600)
        self.assertEqual(holi["sutak_end"], holi["moksha"])
        self.assertFalse(gr.local_view(gr.find("2026-08-12-surya-grahan"), *delhi)["sutak_applies"])

    def test_penumbral_has_no_sutak(self):
        from core.utils import grahan as gr
        view = gr.local_view(gr.find("2027-02-20-chandra-grahan"), 28.61, 77.21, "Asia/Kolkata")
        self.assertTrue(view["visible"])
        self.assertFalse(view["sutak_applies"])

    def test_pages(self):
        for url in ("/grahan/", "/grahan/2027/", "/grahan/2027-08-02-surya-grahan/", "/aahaar/"):
            self.assertEqual(self.client.get(url).status_code, 200, url)
        self.assertEqual(self.client.get("/grahan/2027-08-03-surya-grahan/").status_code, 404)


class KundaliPrivacyTests(TestCase):
    def setUp(self):
        from django.contrib.auth.models import User
        from core.models import Kundali
        self.owner = User.objects.create_user("o", "o@example.com", "pw-12345!")
        self.other = User.objects.create_user("x", "x@example.com", "pw-12345!")
        self.kundali = Kundali.objects.create(
            user=self.owner, name="Saved", birth_date="1990-01-01 12:00:00", birth_place="Delhi", birth_lat=28.6,
            birth_lon=77.2, birth_timezone="Asia/Kolkata", kundali_type="groom",
            planetary_positions={"Moon": {"sign": "Taurus"}}, divisional_charts={"d1": {}},
            ascendant={"sign_sidereal": "Leo", "degree_in_sign": 10}, dashas=[], houses={}, gunmilan={})

    def test_list_and_detail_for_owner(self):
        self.client.force_login(self.owner)
        listing = self.client.get("/my-kundalis/")
        self.assertContains(listing, "Saved")
        self.assertNotContains(listing, "const planetsData")
        detail = self.client.get(f"/kundali/{self.kundali.id}/")
        self.assertEqual(detail.status_code, 200)
        self.assertEqual(len(detail.context["current_transits"]["rows"]), 9)

    def test_other_users_are_refused(self):
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(f"/kundali/{self.kundali.id}/").status_code, 404)
        self.assertEqual(self.client.get(f"/api/kundali/{self.kundali.id}/").status_code, 404)

    def test_login_shows_preview_for_kundali_pages(self):
        self.assertContains(self.client.get("/accounts/login/?next=/my-kundalis/"), "kt-card")
        self.assertNotContains(self.client.get("/accounts/login/"), "kt-card")


class YogaLocalTimeTests(TestCase):
    def test_sunrise_edges_move_between_cities(self):
        from core.utils import muhurat as mu
        start, end = date(2026, 11, 1), date(2026, 11, 2)
        mumbai = mu._special_yogas(start, end, 19.076, 72.8777, "Asia/Kolkata")[0]
        kolkata = mu._special_yogas(start, end, 22.5726, 88.3639, "Asia/Kolkata")[0]
        self.assertTrue(mumbai["start_sunrise"])
        self.assertNotEqual(mumbai["start"], kolkata["start"])
        self.assertEqual(mumbai["end"], kolkata["end"])          # a nakshatra ends at one instant
        self.assertNotEqual(mumbai["end_solar"], kolkata["end_solar"])


class MuhuratRuleTests(TestCase):
    DELHI = (28.61, 77.21, "Asia/Kolkata")

    def test_no_capital_goods_on_days_that_forbid_them(self):
        from core.utils import muhurat as mu
        for key in ("vehicle", "property", "machinery", "business", "appliances"):
            self.assertFalse(mu.PURPOSES[key]["weekdays"] & {0, 2, 6}, key)
        for word in ("machinery", "tractor"):
            self.assertNotIn(word, mu.WEEKDAY_GUIDE[6]["buy"])
            self.assertTrue(mu.WEEKDAY_SHOPPING[6]["capital"].startswith("no purchase"))

    def test_vivah_skips_every_blackout(self):
        from core.utils import muhurat as mu
        start, end = date(2027, 1, 1), date(2027, 12, 31)
        dates = [x["date"] for x in mu.muhurat_dates("vivah", start, end, *self.DELHI)]
        self.assertTrue(dates)
        blocks = mu.blocked_periods(start, end, "vivah", *self.DELHI)
        self.assertEqual({"Kharmas", "Holashtak", "Chaturmas", "Pitru Paksha", "Grahan", "Guru Asta", "Shukra Asta"},
                         {b[2] for b in blocks})
        for d in dates:
            self.assertFalse(any(b[0] <= d <= b[1] for b in blocks), d)

    def test_chaturmas_stops_marriage_but_not_groceries(self):
        from core.utils import muhurat as mu
        start, end = date(2027, 8, 20), date(2027, 8, 28)
        self.assertEqual(mu.muhurat_dates("vivah", start, end, *self.DELHI), [])
        self.assertTrue(mu.muhurat_dates("groceries", date(2027, 8, 1), date(2027, 8, 31), *self.DELHI))


class NamaksharTests(TestCase):
    def test_syllables(self):
        from core.utils.namakshar import from_name
        for name, nak, rashi in (("Rahul", "Chitra", "Tula"), ("राहुल", "Chitra", "Tula"), ("Karan", "Mrigashira", "Mithun"),
                                 ("Neha", "Anuradha", "Vrishchik"), ("टीना", "Purva Phalguni", "Simha"), ("Krishna", "Mrigashira", "Mithun")):
            hit = from_name(name)
            self.assertEqual((hit["nakshatra"], hit["rashi"]), (nak, rashi), name)

    def test_milan_by_name_needs_no_birth_details_and_gives_no_dosha_verdict(self):
        import json
        res = self.client.post("/compatibility/calculate/", json.dumps({"mode": "name", "person1_name": "Rahul", "person2_name": "Priya"}),
                               content_type="application/json").json()
        self.assertTrue(res["success"])
        self.assertEqual(len(res["ashtakoot"]["koot_details"]), 8)
        self.assertEqual(res["doshas"], {})


class RemovedRouteTests(TestCase):
    def test_old_eclipse_urls_are_gone(self):
        self.assertEqual(self.client.get("/eclipses/update/").status_code, 404)
        self.assertEqual(self.client.get("/eclipses/1/path/").status_code, 404)

    def test_guest_charts_are_private_to_their_browser(self):
        # Owner's rule (2026-11-18): no sign-up is needed to make a kundali. A guest's chart is saved without a
        # user and only the browser that made it can open it (see KundaliSearchPagesTests for the full flow).
        from core.models import Kundali
        res = self.client.post("/kundali/generate", {"name": "X", "birth_date": "2000-01-01", "birth_time": "06:00",
                                                     "lat": "25.3", "lon": "83.0", "timezone": "Asia/Kolkata"})
        self.assertEqual(res.status_code, 302)
        self.assertIsNone(Kundali.objects.get().user)
        self.assertEqual(self.client_class().get(res["Location"]).status_code, 404)


class HindiSiteTests(TestCase):
    def test_hindi_lives_under_its_own_url_and_english_is_unchanged(self):
        en, hi = self.client.get("/aahaar/"), self.client.get("/hi/aahaar/")
        self.assertEqual((en.status_code, hi.status_code), (200, 200))
        self.assertContains(en, "Aahaar and Ritucharya")
        self.assertContains(hi, "आहार और ऋतुचर्या")
        self.assertContains(hi, '<html lang="hi">')
        self.assertContains(hi, 'hreflang="en"')


# ---------------------------------------------------------------------------
# Paid PDFs, festival puja muhurats, money muhurats, Aahaar rhythm, Grahan years
# ---------------------------------------------------------------------------

from datetime import datetime, timedelta  # noqa: E402

from django.contrib.auth.models import User  # noqa: E402
from django.test import RequestFactory, override_settings  # noqa: E402

TEST_KEYS = dict(RAZORPAY_KEY_ID="rzp_test_x", RAZORPAY_KEY_SECRET="secret", RAZORPAY_WEBHOOK_SECRET="hooksecret",
                 PHONEPE_CLIENT_ID="", PHONEPE_CLIENT_SECRET="", PHONEPE_WEBHOOK_USER="u", PHONEPE_WEBHOOK_PASSWORD="p")


def _kundali(user, name="Test Native"):
    import pytz
    from core.kundali_calculator import KundaliCalculator
    from core.models import Kundali
    from core.view_kundali import save_dashas_to_database
    tz = pytz.timezone("Asia/Kolkata")
    dt = tz.localize(datetime(1991, 10, 22, 9, 5))
    data = KundaliCalculator(dt, 19.076, 72.8777, 5.5).calculate_all_data()
    k = Kundali.objects.create(user=user, name=name, birth_date=dt.replace(tzinfo=None), birth_place="Mumbai",
                               birth_lat=19.076, birth_lon=72.8777, birth_timezone="Asia/Kolkata",
                               planetary_positions=data["d1_chart"], divisional_charts=data["divisional_charts"],
                               houses=data["houses"], ascendant=data["ascendant"], dashas=data["structured_dashas"])
    save_dashas_to_database(k, data["structured_dashas"])
    return k


class CurrencyTests(TestCase):
    def setUp(self):
        self.rf = RequestFactory()

    def _req(self, **meta):
        from django.contrib.sessions.backends.db import SessionStore
        cookies = meta.pop("cookies", {})
        r = self.rf.get("/", **meta)
        r.session = SessionStore()
        r.COOKIES.update(cookies)
        return r

    def test_india_pays_rupees_and_the_world_pays_dollars(self):
        from core.utils.payments import detect_currency, format_price
        self.assertEqual(detect_currency(self._req(HTTP_CF_IPCOUNTRY="IN")), "INR")
        self.assertEqual(detect_currency(self._req(HTTP_CF_IPCOUNTRY="US")), "USD")
        self.assertEqual(detect_currency(self._req(cookies={"va_tz": "Asia%2FKolkata"})), "INR")
        self.assertEqual(detect_currency(self._req(cookies={"va_tz": "America%2FNew_York"})), "USD")
        self.assertEqual((format_price("kundali_pdf", "INR"), format_price("kundali_pdf", "USD")), ("₹500", "$20"))
        self.assertEqual((format_price("aahaar_pdf", "INR"), format_price("aahaar_pdf", "USD")), ("₹100", "$5"))

    def test_country_header_decides_and_cannot_be_switched(self):
        from core.utils.payments import currency_from_country, detect_currency
        r = self._req(HTTP_CF_IPCOUNTRY="IN", QUERY_STRING="currency=USD")
        self.assertEqual(detect_currency(r), "INR")
        self.assertEqual(currency_from_country(r), "INR")
        self.assertIsNone(currency_from_country(self._req()))       # no CDN header: the switch is offered
        self.assertEqual(detect_currency(self._req(QUERY_STRING="currency=USD")), "USD")

    def test_phonepe_is_never_offered_for_dollars(self):
        from core.utils.payments import gateways_for
        with override_settings(DEBUG=False, PHONEPE_CLIENT_ID="id", PHONEPE_CLIENT_SECRET="s", RAZORPAY_KEY_ID="k",
                               RAZORPAY_KEY_SECRET="s"):
            self.assertEqual(gateways_for("INR"), ["razorpay", "phonepe"])
            self.assertEqual(gateways_for("USD"), ["razorpay"])


@override_settings(DEBUG=True, **TEST_KEYS)
class PaymentFlowTests(TestCase):
    def setUp(self):
        import tempfile
        from django.conf import settings
        self._pdf_dir = tempfile.TemporaryDirectory()
        stores = dict(settings.STORAGES, pdfs={"BACKEND": "django.core.files.storage.FileSystemStorage",
                                               "OPTIONS": {"location": self._pdf_dir.name, "base_url": None}})
        self._override = override_settings(STORAGES=stores)
        self._override.enable()

    def tearDown(self):
        self._override.disable()
        self._pdf_dir.cleanup()

    def test_pdf_is_saved_once_and_served_from_storage_until_purged(self):
        from core.models import Purchase
        from core.utils import pdf_store
        from django.core.files.storage import storages
        from django.utils import timezone
        self._buy_aahaar(self.client)
        p = Purchase.objects.get()
        first = self.client.get(f"/pay/order/{p.token}/download/").content
        name = pdf_store.path_for(p, "en")
        self.assertTrue(storages["pdfs"].exists(name))
        self.assertEqual(self.client.get(f"/pay/order/{p.token}/download/").content, first)   # same file again
        Purchase.objects.filter(pk=p.pk).update(paid_at=timezone.now() - timedelta(days=60))
        self.assertEqual(pdf_store.purge_expired(30)[0], 1)
        self.assertFalse(storages["pdfs"].exists(name))

    def _buy_aahaar(self, client, gateway="dev"):
        return client.post("/pay/aahaar/?currency=INR", {"date": "2026-11-10", "name": "Asha", "email": "asha@example.com",
                                                         "lang": "en", "gateway": gateway})

    def test_guest_buys_aahaar_and_only_the_buyer_downloads(self):
        from core.models import Purchase
        res = self._buy_aahaar(self.client)
        p = Purchase.objects.get()
        self.assertEqual((p.status, p.amount, p.currency, p.product), ("paid", 10000, "INR", "aahaar_pdf"))
        self.assertRedirects(res, f"/pay/order/{p.token}/")
        pdf = self.client.get(f"/pay/order/{p.token}/download/")
        self.assertEqual(pdf["Content-Type"], "application/pdf")
        self.assertTrue(pdf.content.startswith(b"%PDF"))
        import io
        import pikepdf
        doc = pikepdf.open(io.BytesIO(pdf.content))
        self.assertTrue(doc.is_encrypted)
        self.assertFalse(doc.allow.extract)
        self.assertTrue(doc.allow.print_highres)
        self.assertEqual(str(doc.docinfo["/OrderRef"]), p.ref)
        stranger = self.client_class()
        self.assertEqual(stranger.get(f"/pay/order/{p.token}/download/").status_code, 302)
        self.assertEqual(stranger.post(f"/pay/order/{p.token}/", {"email": "nope@example.com"}).status_code, 403)
        self.assertContains(stranger.post(f"/pay/order/{p.token}/", {"email": "ASHA@example.com"}), "Download PDF")

    def test_downloads_stop_at_the_limit(self):
        from core.models import Purchase
        from core.utils.payments import DOWNLOAD_LIMIT
        self._buy_aahaar(self.client)
        p = Purchase.objects.get()
        Purchase.objects.filter(pk=p.pk).update(download_count=DOWNLOAD_LIMIT)
        self.assertRedirects(self.client.get(f"/pay/order/{p.token}/download/"), f"/pay/order/{p.token}/")

    def test_checkout_rejects_a_bad_email_and_states_the_price(self):
        res = self.client.get("/pay/aahaar/?currency=USD")
        self.assertContains(res, "$5")
        res = self.client.post("/pay/aahaar/", {"name": "A", "email": "not-an-email", "gateway": "dev"})
        self.assertEqual(res.status_code, 400)

    def test_razorpay_needs_a_valid_signature(self):
        import hashlib
        import hmac
        from unittest import mock
        from core.models import Purchase
        with mock.patch("core.utils.payments.razorpay_create_order", return_value="order_ABC"):
            res = self._buy_aahaar(self.client, gateway="razorpay")
        self.assertContains(res, "checkout.razorpay.com")
        p = Purchase.objects.get()
        self.assertEqual(p.status, "created")
        bad = self.client.post("/pay/razorpay/verify/", {"token": p.token, "razorpay_order_id": "order_ABC",
                                                         "razorpay_payment_id": "pay_1", "razorpay_signature": "forged"})
        self.assertEqual(bad.status_code, 400)
        p.refresh_from_db()
        self.assertEqual(p.status, "created")
        sig = hmac.new(b"secret", b"order_ABC|pay_1", hashlib.sha256).hexdigest()
        self.client.post("/pay/razorpay/verify/", {"token": p.token, "razorpay_order_id": "order_ABC",
                                                   "razorpay_payment_id": "pay_1", "razorpay_signature": sig})
        p.refresh_from_db()
        self.assertEqual((p.status, p.gateway_payment_id), ("paid", "pay_1"))

    def test_webhooks_check_their_signatures_and_the_amount(self):
        import hashlib
        import hmac
        import json
        from unittest import mock
        from core.models import Purchase
        with mock.patch("core.utils.payments.razorpay_create_order", return_value="order_W"):
            self._buy_aahaar(self.client, gateway="razorpay")
        p = Purchase.objects.get()

        def hook(amount):
            body = json.dumps({"event": "payment.captured", "payload": {"payment": {"entity": {
                "id": "pay_W", "order_id": "order_W", "amount": amount, "currency": "INR"}}}}).encode()
            sig = hmac.new(b"hooksecret", body, hashlib.sha256).hexdigest()
            return self.client.post("/pay/webhook/razorpay/", body, content_type="application/json",
                                    HTTP_X_RAZORPAY_SIGNATURE=sig)
        self.assertEqual(self.client.post("/pay/webhook/razorpay/", b"{}", content_type="application/json",
                                          HTTP_X_RAZORPAY_SIGNATURE="x").status_code, 400)
        hook(100)                                  # wrong amount: ignored
        p.refresh_from_db()
        self.assertEqual(p.status, "created")
        hook(10000)
        p.refresh_from_db()
        self.assertEqual(p.status, "paid")
        self.assertEqual(self.client.post("/pay/webhook/phonepe/", b"{}", content_type="application/json",
                                          HTTP_AUTHORIZATION="wrong").status_code, 400)

    def test_kundali_report_is_for_its_owner_only(self):
        owner = User.objects.create_user("owner", "owner@example.com", "pw-12345!")
        other = User.objects.create_user("other", "other@example.com", "pw-12345!")
        k = _kundali(owner)
        self.assertEqual(self.client.get(f"/pay/kundali/{k.id}/").status_code, 302)       # login first
        self.client.force_login(other)
        self.assertEqual(self.client.get(f"/pay/kundali/{k.id}/").status_code, 404)
        self.client.force_login(owner)
        self.assertContains(self.client.get(f"/pay/kundali/{k.id}/?currency=INR"), "₹500")
        self.client.post(f"/pay/kundali/{k.id}/", {"name": "Test Native", "email": "owner@example.com", "lang": "hi",
                                                   "gateway": "dev"})
        from core.models import Purchase
        p = Purchase.objects.get()
        self.assertEqual((p.amount, p.kundali_id, p.language), (50000, k.id, "hi"))
        pdf = self.client.get(f"/pay/order/{p.token}/download/")
        self.assertTrue(pdf.content.startswith(b"%PDF"))
        self.client.force_login(other)
        self.assertEqual(self.client.get(f"/pay/order/{p.token}/download/").status_code, 302)


class KundaliReportTests(TestCase):
    def test_report_has_every_varga_dashas_and_both_languages(self):
        from core.pdf import kundali_report as kr
        k = _kundali(None)
        data = kr.collect(k, datetime(2026, 11, 10, 12, 0))
        self.assertEqual(len(data["vargas"]), 17)
        self.assertEqual(data["asc_sign"], 7)                  # Scorpio lagna
        self.assertEqual(data["current"]["md"]["planet"], "Venus")
        self.assertEqual(len(data["current"]["pds"]), 9)
        self.assertAlmostEqual((data["current"]["pds"][-1]["end_date"] - data["current"]["ad"]["end_date"]).total_seconds(), 0, delta=5)
        for lang in ("en", "hi"):
            self.assertTrue(kr.build(k, lang=lang, licensee="T", email="t@example.com", order_ref="VA1").startswith(b"%PDF"))


class FestivalPujaMuhuratTests(TestCase):
    """Delhi timings checked against published panchang timings."""
    DELHI = (28.6139, 77.2090, "Asia/Kolkata")

    def _best(self, slug, d):
        from core.utils import festival_muhurat as fm
        res = fm._compute(slug, fm.RECIPES[slug], d, *self.DELHI)
        w = next(w for w in res["windows"] if w["best"])
        return w["spans"][0]["start"], w["spans"][0]["end"]

    def assertNear(self, dt, hhmm, minutes=3):
        h, m = map(int, hhmm.split(":"))
        target = dt.replace(hour=h, minute=m, second=0, microsecond=0)
        if abs((dt - target).total_seconds()) > 12 * 3600:
            target += timedelta(days=1 if dt > target else -1)
        self.assertLessEqual(abs((dt - target).total_seconds()), minutes * 60, f"{dt:%H:%M} vs {hhmm}")

    def test_diwali_2025_lakshmi_puja(self):
        a, b = self._best("diwali", date(2025, 10, 20))
        self.assertNear(a, "19:08")
        self.assertNear(b, "20:18")

    def test_holika_dahan_2025_waits_for_bhadra_and_ends_at_madhya_ratri(self):
        a, b = self._best("holika-dahan", date(2025, 3, 13))
        self.assertNear(a, "23:26")
        self.assertNear(b, "00:30")

    def test_raksha_bandhan_2025_runs_from_sunrise_to_purnima_end(self):
        a, b = self._best("raksha-bandhan", date(2025, 8, 9))
        self.assertNear(a, "05:47")
        self.assertNear(b, "13:24")

    def test_janmashtami_uses_the_whole_nishita_kaal(self):
        a, b = self._best("krishna-janmashtami", date(2026, 9, 4))
        self.assertGreaterEqual((b - a).total_seconds(), 40 * 60)

    def test_festival_page_shows_the_puja_time(self):
        res = self.client.get("/festivals/2025/diwali/?city=New+Delhi")
        self.assertContains(res, "Puja muhurat in")
        self.assertContains(res, "19:08")


class MoneyMuhuratAndColourTests(TestCase):
    def test_no_borrowing_on_tuesday_and_no_lending_on_tuesday_or_wednesday(self):
        from core.utils import muhurat as mu
        start, end = date(2026, 1, 1), date(2026, 3, 31)
        loan = mu.muhurat_dates("loan", start, end, 28.61, 77.21, "Asia/Kolkata")
        lend = mu.muhurat_dates("lending", start, end, 28.61, 77.21, "Asia/Kolkata")
        self.assertTrue(loan and lend)
        self.assertNotIn("Tuesday", {d["weekday"] for d in loan})
        self.assertFalse({"Tuesday", "Wednesday"} & {d["weekday"] for d in lend})

    def test_colours_follow_day_ritu_and_maas(self):
        from core.utils.muhurat import colour_guide
        g = colour_guide(4, "Vasanta", "Magha")
        self.assertEqual(g["day"]["wear"][0][0], "Yellow")
        self.assertTrue(g["ritu_wear"] and g["maas_wear"])

    def test_shubh_muhurat_page_has_money_and_colours(self):
        res = self.client.get("/shubh-muhurat/?date=2026-11-12")
        self.assertContains(res, "What to wear today")
        self.assertContains(res, "Taking a Loan (Rin Grahan)")
        self.assertEqual(self.client.get("/shubh-muhurat/investment/2026/").status_code, 200)


class AahaarAndGrahanTests(TestCase):
    def test_eight_pahars_cover_sunrise_to_sunrise(self):
        from core.utils.aahaar import daily_rhythm
        r = daily_rhythm(date(2026, 11, 10), 28.61, 77.21, "Asia/Kolkata")
        self.assertEqual(len(r["pahars"]), 8)
        self.assertEqual(r["pahars"][0]["start"], r["sunrise"])
        self.assertEqual(r["pahars"][-1]["end"], r["next_sunrise"])
        for a, b in zip(r["pahars"], r["pahars"][1:]):
            self.assertEqual(a["end"], b["start"])

    def test_aahaar_page_states_the_pdf_price_before_the_click(self):
        res = self.client.get("/aahaar/?currency=USD")
        self.assertContains(res, "Download PDF · $5")
        for section in ("pahar-bar", "region-grid", "food-chip", "Pregnant women", "Before workout"):
            self.assertContains(res, section)

    def test_grahan_lists_the_last_ten_years(self):
        from django.utils import timezone
        res = self.client.get("/grahan/")
        this_year = timezone.now().year
        self.assertContains(res, f'value="{this_year - 10}"')
        self.assertContains(res, f"/grahan/{this_year + 5}/")


class ParashariVargaTests(TestCase):
    """Jagannatha Hora's default 'Traditional Parasara' vargas (BPHS ch. 6)."""
    def test_rules_at_known_points(self):
        from core.utils.varga import varga_sign
        # D-2 is JHora's default Uma-Shambhu hora ("D-2 (US)")
        self.assertEqual(varga_sign(5, 2), 0)          # Aries 1st half: Aries
        self.assertEqual(varga_sign(20, 2), 1)         # Aries 2nd half: Taurus
        self.assertEqual(varga_sign(35, 2), 3)         # Taurus (even) 1st half: Cancer
        self.assertEqual(varga_sign(50, 2), 2)         # Taurus 2nd half: Gemini
        self.assertEqual(varga_sign(95, 2), 7)         # Cancer 1st half: Scorpio
        self.assertEqual(varga_sign(335, 2), 11)       # Pisces 1st half: Pisces
        self.assertEqual(varga_sign(25, 3), 8)         # Aries 25°: 9th from Aries (Sagittarius)
        self.assertEqual(varga_sign(32, 10), 9)        # Taurus 2°: even sign starts from the 9th (Capricorn)
        self.assertEqual(varga_sign(32, 30), 1)        # Taurus 2°: Venus' trimsamsha (Taurus)
        self.assertEqual(varga_sign(3, 30), 0)         # Aries 3°: Mars (Aries)
        self.assertEqual(varga_sign(29.9, 60), 11)     # Aries, last shashtiamsha: 60th part from Aries
        self.assertEqual(varga_sign(90.5, 24), 3)      # Cancer (even) starts from Cancer

    def test_d9_and_d27_match_the_cyclic_formula(self):
        from core.utils.varga import varga_sign
        for lon in [x * 0.37 for x in range(970)]:
            s, d = int(lon // 30), lon % 30
            for n in (7, 9, 16, 20, 27):
                self.assertEqual(varga_sign(lon, n), (s * n + int(d // (30 / n))) % 12)


class KundaliUrlGuessingTests(TestCase):
    def test_no_route_serves_another_users_kundali(self):
        from django.contrib.auth.models import User
        from core.models import Kundali
        owner = User.objects.create_user("own", "own@example.com", "pw-12345!")
        guest = User.objects.create_user("guess", "g@example.com", "pw-12345!")
        k = Kundali.objects.create(user=owner, name="Private", birth_date="1990-01-01 12:00:00", birth_place="Delhi",
                                   birth_lat=28.6, birth_lon=77.2, planetary_positions={}, divisional_charts={},
                                   ascendant={}, dashas=[], houses={}, gunmilan={})
        self.client.force_login(guest)
        for url in (f"/kundali/{k.id}/", f"/api/kundali/{k.id}/", f"/pay/kundali/{k.id}/"):
            self.assertEqual(self.client.get(url).status_code, 404, url)
        self.client.post(f"/kundali/{k.id}/delete/")
        self.assertTrue(Kundali.objects.filter(id=k.id).exists())
        self.client.logout()
        self.assertNotEqual(self.client.get(f"/kundali/{k.id}/").status_code, 200)


class DoshaPariharaTests(TestCase):
    def test_mangal_exceptions_and_jupiter_aspect(self):
        from core.utils.dosha_remedies import mangal_dosha
        base = {"Sun": 0, "Moon": 5, "Venus": 5, "Jupiter": 2, "Saturn": 10, "Mercury": 1, "Rahu": 2, "Ketu": 8}
        lons = {k: v * 30 + 15 for k, v in base.items()}
        # Mars in Libra in the 12th from a Scorpio lagna: listed sign-house exception
        r = mangal_dosha({**base, "Mars": 6}, {**lons, "Mars": 195}, 7, refs=("Lagna",))
        self.assertTrue(r["present"] and r["cancelled"])
        # Mars in Gemini, 8th from a Scorpio lagna, with Jupiter in Aquarius: Mars is 5th from Jupiter
        r = mangal_dosha({**base, "Mars": 2, "Jupiter": 10}, {**lons, "Mars": 75}, 7, refs=("Lagna",))
        self.assertIn("jup_aspect", [k for k, _ in r["parihara"]])
        # Mars in Gemini in the 7th from Sagittarius lagna, Jupiter in Leo (Mars 11th from it): no parihara
        r = mangal_dosha({**base, "Mars": 2, "Jupiter": 4, "Sun": 9}, {**lons, "Mars": 75, "Sun": 285}, 8,
                         refs=("Lagna",))
        self.assertTrue(r["present"] and not r["cancelled"])

    def test_both_partners_manglik_balance_out(self):
        from core.utils.kundali_milan import MangalDoshaAnalyzer

        class K:
            def __init__(self):
                self.planets = {"Mars": {"house": 7, "zodiac_sign": "Mithun", "longitude": 75},
                                "Jupiter": {"house": 11, "zodiac_sign": "Simha", "longitude": 135},
                                "Sun": {"house": 10, "zodiac_sign": "Kark", "longitude": 105},
                                "Moon": {"house": 1, "zodiac_sign": "Dhanu", "longitude": 245}}
        report = MangalDoshaAnalyzer.analyze_cancellation(K(), K())
        self.assertTrue(report["partner1_manglik"] and report["partner2_manglik"])
        self.assertTrue(report["mutual_cancellation"] and report["cancelled"])

    def test_gand_mool(self):
        from core.utils.dosha_remedies import gand_mool
        self.assertTrue(gand_mool(2)["present"])                       # Ashwini pada 1
        self.assertEqual(gand_mool(2)["severity"], "high")
        self.assertFalse(gand_mool(50)["present"])                     # Rohini
        self.assertEqual(gand_mool(359)["nakshatra"], "Revati")


class MoneyDayTextTests(TestCase):
    def test_text_changes_with_the_weekday(self):
        from core.utils import muhurat as mu
        tue = {m["key"]: m for m in mu.day_guidance(date(2026, 11, 10), 28.61, 77.21, "Asia/Kolkata")["money"]}
        wed = {m["key"]: m for m in mu.day_guidance(date(2026, 11, 11), 28.61, 77.21, "Asia/Kolkata")["money"]}
        self.assertIn("best day to repay", tue["repay"]["today"])
        self.assertIn("never borrow", tue["loan"]["today"])
        self.assertNotEqual(tue["repay"]["today"], wed["repay"]["today"])


class RegionalAahaarTests(TestCase):
    def test_every_region_has_three_full_seasons(self):
        from core.utils.aahaar_foods import REGIONS
        for r in REGIONS:
            for season in ("winter", "summer", "monsoon"):
                for field in ("dishes", "grains", "dals", "vegetables", "fruits", "spices", "avoid"):
                    self.assertTrue(r["seasons"][season][field], (r["key"], season, field))

    def test_sayings_stay_in_their_region(self):
        from core.utils.aahaar import sayings_for
        south = " ".join(s["text"] for s in sayings_for("tamilnadu"))
        self.assertNotIn("चैते गुड़", south)
        self.assertIn("நொறுங்கத்", south)
        self.assertIn("चैते गुड़", " ".join(s["text"] for s in sayings_for("up")))

    def test_page_defaults_to_the_visitors_region_and_one_currency(self):
        from core.utils.aahaar_regions import region_for_place
        self.assertEqual(region_for_place("Chennai"), "tamilnadu")
        self.assertEqual(region_for_place("Dharwad town", 15.46, 75.0), "karnataka")
        self.assertEqual(region_for_place("Coimbatore"), "tamilnadu")
        self.assertIsNone(region_for_place("London", 51.5, -0.1))
        session = self.client.session
        session.update({"lat": 9.93, "lon": 76.26, "city": "Kochi", "timezone": "Asia/Kolkata"})
        session.save()
        res = self.client.get("/aahaar/?currency=INR")
        self.assertEqual(res.context["my_region"], "kerala")
        self.assertContains(res, "What not to eat")
        self.assertNotContains(res, "$5")


class NaamkaranTests(TestCase):
    def test_pada_syllables_and_rashi_letters(self):
        from core.utils import naamkaran as nk
        span = 360 / 27
        r = nk.reading(0.5)                                  # Ashwini pada 1
        self.assertEqual((r["nakshatra"], r["pada"], r["letter"]), ("Ashwini", 1, "चु"))
        r = nk.reading(26 * span + 3.5 * span / 4)           # Revati pada 4
        self.assertEqual(r["letter"], "ची")
        self.assertEqual(r["rashi"][0], "Meena")
        self.assertEqual([d for d, _ in nk.rashi_letters(0)], "चु चे चो ला ली लू ले लो अ".split())

    def test_names_match_by_first_sound(self):
        from core.utils.naamkaran import akshara_key, names_for
        self.assertEqual(akshara_key("कमल"), akshara_key("का"))      # short and long a are one sound
        self.assertEqual(akshara_key("आदित्य"), "अ")
        self.assertEqual(akshara_key("प्रिया"), "पि")                  # conjunct: first consonant + cluster vowel
        self.assertEqual(akshara_key("कृष्ण"), "कि")                   # कृ read as कि
        self.assertEqual(akshara_key("ऋषभ"), "रि")
        self.assertEqual(akshara_key("कौशल्या"), "को")                 # औ ~ ओ
        self.assertEqual(akshara_key("बकुल"), "व")                    # ब ~ व
        self.assertEqual(akshara_key("शिव"), "सि")                    # श + vowel joins the स row
        self.assertEqual(akshara_key("शशांक"), "श")                   # bare श stays with Hasta's ष
        self.assertTrue(all(n["gender"] == "f" for n in names_for(["अ"], "f")))
        self.assertIn("Arjun", [n["roman"] for n in names_for(["अ"])])

    def test_every_name_can_be_shown_and_none_is_listed_twice(self):
        from core.utils import naamkaran as nk
        heads = {nk.akshara_key(s)[0] for n in nk.NAKSHATRAS for s in n[3].split()}
        self.assertEqual([n[0] for n in nk.NAMES if nk.akshara_key(n[0])[0] not in heads], [])
        self.assertEqual(len({n[0] for n in nk.NAMES}), len(nk.NAMES))
        self.assertTrue(all(n[2] in "mf" and n[3] == n[3].strip() and n[3] for n in nk.NAMES))

    def test_page(self):
        res = self.client.get("/naamkaran/?nak=12&pada=1&gender=m")   # Hasta pada 1: पू
        self.assertContains(res, "पू")
        self.assertContains(res, "Pushkar")
        self.assertNotContains(res, "Pooja")                         # a girl's name, filtered out


class PreferenceTests(TestCase):
    def test_visitor_preferences_live_in_the_session(self):
        res = self.client.post("/preferences/", {"food_region": "up", "month_system": "amanta", "next": "/aahaar/"})
        self.assertEqual(res["Location"], "/aahaar/")
        res = self.client.get("/aahaar/")
        self.assertContains(res, 'aria-selected="true" data-key="up"')

    def test_native_state_picks_the_region_and_is_saved_on_the_profile(self):
        from django.contrib.auth.models import User
        u = User.objects.create_user("roots", password="x-pass-123")
        self.client.force_login(u)
        self.client.post("/preferences/", {"native_state": "Jaunpur", "next": "/"})   # not a state: ignored
        u.profile.refresh_from_db()
        self.assertEqual(u.profile.native_state, "")
        self.client.post("/preferences/", {"native_state": "Uttar Pradesh", "next": "/"})
        u.profile.refresh_from_db()
        self.assertEqual(u.profile.native_state, "Uttar Pradesh")
        res = self.client.get("/aahaar/?city=Pune")                  # lives in Maharashtra, roots in UP
        self.assertContains(res, 'aria-selected="true" data-key="up"')

    def test_month_in_system(self):
        from core.utils.prefs import month_in_system
        self.assertEqual(month_in_system("Kartika", True, "amanta"), "Ashwina")      # Krishna paksha: previous month
        self.assertEqual(month_in_system("Kartika", False, "amanta"), "Kartika")     # Shukla: same name
        self.assertEqual(month_in_system("Chaitra", True, "amanta"), "Phalguna")
        self.assertEqual(month_in_system("Kartika", True, "purnimanta"), "Kartika")

    def test_aahaar_shows_the_chosen_month_system(self):
        self.client.post("/preferences/", {"month_system": "amanta", "next": "/"})
        self.assertContains(self.client.get("/aahaar/?date=2026-11-01"), "(Amanta)")
        self.assertContains(self.client.get("/aahaar/?date=2026-11-01"), "Drik (sayana)")

    def test_unknown_values_and_foreign_redirects_are_ignored(self):
        res = self.client.post("/preferences/", {"food_region": "atlantis", "next": "https://example.com/"})
        self.assertEqual(res["Location"], "/")
        self.assertEqual(self.client.session.get("pref_food_region"), "")


class WelcomePageTests(TestCase):
    def test_landing_page_is_home_and_panchang_moved(self):
        res = self.client.get("/")
        self.assertContains(res, "Tithi")
        self.assertContains(res, "landing/grahan-globe.webp")
        self.assertContains(res, "/kundali/create")
        self.assertContains(res, 'href="/panchang/"')
        self.assertNotContains(res, "Tested against Kashi")
        self.assertRedirects(self.client.get("/welcome/"), "/", status_code=301)
        self.assertContains(self.client.get("/panchang/"), "date-picker-form")

    def test_templates_are_not_served_as_static_files(self):
        from django.contrib.staticfiles import finders
        self.assertIsNone(finders.find("base.html"))


class AccountTests(TestCase):
    PW = "Xk9!account-Long"

    def _user(self, email="a@example.com"):
        from django.contrib.auth.models import User
        from .models import Kundali
        user = User.objects.create_user(username=email.split("@")[0], email=email, password=self.PW)
        Kundali.objects.create(user=user, name="K", birth_date=datetime(1990, 1, 1, 10, 0), birth_place="Delhi",
                               birth_lat=28.6, birth_lon=77.2)
        return user

    def test_delete_account_needs_password_and_confirmation_then_removes_everything(self):
        from django.contrib.auth.models import User
        from .models import Kundali, UserProfile
        user = self._user()
        self.client.force_login(user)
        self.client.post("/account/delete/", {"password": self.PW, "confirm": "nope"})
        self.client.post("/account/delete/", {"password": "wrong", "confirm": "DELETE"})
        self.assertTrue(User.objects.filter(pk=user.pk).exists())
        res = self.client.post("/account/delete/", {"password": self.PW, "confirm": "DELETE"})
        self.assertRedirects(res, "/", fetch_redirect_response=False)
        self.assertFalse(User.objects.filter(pk=user.pk).exists())
        self.assertFalse(Kundali.objects.filter(user_id=user.pk).exists())
        self.assertFalse(UserProfile.objects.filter(user_id=user.pk).exists())

    def test_register_after_a_deleted_account_does_not_collide(self):
        from django.contrib.auth.models import User
        User.objects.create_user(username="dup", email="dup@example.com", password=self.PW)
        User.objects.create_user(username="dup2", email="x@example.com", password=self.PW)
        User.objects.get(username="dup").delete()
        res = self.client.post("/register/", {"full_name": "D", "email": "dup2@example.com", "password1": self.PW,
                                              "password2": self.PW})
        self.assertEqual(User.objects.filter(email="dup2@example.com").count(), 1)
        self.assertEqual(res.status_code, 302)

    def test_email_check(self):
        self._user("taken@example.com")
        self.assertEqual(self.client.get("/register/check-email/?email=TAKEN@example.com").json()["available"], False)
        self.assertEqual(self.client.get("/register/check-email/?email=free@example.com").json()["available"], True)
        self.assertEqual(self.client.get("/register/check-email/?email=nonsense").json()["valid"], False)

    def test_login_is_throttled_after_ten_failures(self):
        from django.core.cache import cache
        cache.clear()
        for _ in range(10):
            self.assertEqual(self.client.post("/accounts/login/", {"username": "z@example.com", "password": "x"}).status_code, 200)
        self.assertEqual(self.client.post("/accounts/login/", {"username": "z@example.com", "password": "x"}).status_code, 429)
        cache.clear()

    def test_anonymous_kundali_delete_and_bad_coordinates_are_refused(self):
        self.assertEqual(self.client.post("/kundali/1/delete/").status_code, 302)   # to login, not a 500
        self.client.force_login(self._user())
        self.client.post("/profile/update-location/", {"city": "X", "latitude": "999", "longitude": "nan"})
        from .models import UserProfile
        self.assertNotEqual(UserProfile.objects.get(user__email="a@example.com").latitude, 999)

    def test_panchang_api_does_not_leak_tracebacks(self):
        res = self.client.get("/api/panchang/2025/13/40/25/70/abc/def/x")
        self.assertNotIn("Traceback", res.content.decode())



import re  # noqa: E402


class HardeningTests(TestCase):
    def test_csp_header_and_nonced_scripts(self):
        res = self.client.get("/")
        csp = res["Content-Security-Policy"]
        nonce = re.search(r"nonce-([\w-]+)", csp).group(1)
        self.assertIn("'strict-dynamic'", csp)
        self.assertIn("object-src 'none'", csp)
        for tag in re.findall(r"<script[^>]*>", res.content.decode()):
            self.assertIn(f'nonce="{nonce}"', tag)
        self.assertNotIn(' onclick="', res.content.decode())

    def test_admin_moved(self):
        from django.conf import settings
        self.assertEqual(self.client.get("/admin/").status_code, 404)
        self.assertEqual(self.client.get("/" + settings.ADMIN_URL).status_code, 302)

    def test_heavy_endpoints_are_rate_limited(self):
        from django.core.cache import cache
        cache.clear()
        codes = [self.client.post("/compatibility/calculate/", '{"mode":"name","person1_name":"Ram","person2_name":"Sita"}',
                                  content_type="application/json").status_code for _ in range(22)]
        self.assertIn(429, codes)
        cache.clear()

    def test_impossible_date_is_404_not_500(self):
        self.assertEqual(self.client.get("/panchang/2025/2/30/10/").status_code, 404)

    def test_spoofed_forwarded_for_is_ignored(self):
        from django.test import RequestFactory, override_settings
        from .views.user_views import client_ip
        req = RequestFactory().get("/", HTTP_X_FORWARDED_FOR="6.6.6.6, 203.0.113.9", REMOTE_ADDR="10.0.0.1")
        with override_settings(NUM_PROXIES=1):
            self.assertEqual(client_ip(req), "203.0.113.9")
        with override_settings(NUM_PROXIES=0):
            self.assertEqual(client_ip(req), "10.0.0.1")

    def test_google_button_posts(self):
        html = self.client.get("/register/").content.decode()
        self.assertRegex(html, r'<form method="post" action="/accounts/google/login/')


class AahaarAuditTests(TestCase):
    """The November 2026 audit of the Aahaar PDF: rule clashes, ritu frame, regions and ingredients."""

    def test_clashing_rules_are_named_and_resolved(self):
        from core.utils.aahaar import day_guidance
        g = day_guidance("Hemanta", "Kartika", "Shukla Chaturthi", "Friday")
        text = " ".join(c["text"] for c in g["clashes"])
        self.assertIn("Radish", text)                    # month verse favours it, Chaturthi sets it aside
        self.assertIn("leave radish out today", text)
        self.assertIn("leave dals out until Devutthana Ekadashi", text)
        self.assertIn("buttermilk", text)                # Friday curd vs Kartika buttermilk
        self.assertEqual([x["rank"] for x in g["layers"]], sorted(x["rank"] for x in g["layers"]))
        self.assertEqual(len(g["precedence"]), 4)

    def test_chaturmas_ends_on_devutthana_ekadashi(self):
        from core.utils.aahaar import chaturmas_item
        self.assertEqual(chaturmas_item("Kartika", "Shukla Ekadashi"), "dals (dvidala)")
        self.assertIsNone(chaturmas_item("Kartika", "Shukla Dwadashi"))
        self.assertIsNone(chaturmas_item("Kartika", "Purnima"))
        self.assertEqual(chaturmas_item("Kartika", "Krishna Dwadashi"), "dals (dvidala)")

    def test_ritus_are_dated_by_the_sayana_sun_not_lunar_months(self):
        from core.utils.aahaar import RITU
        for name, r in RITU.items():
            self.assertIn("sayana", r["months"], name)
            self.assertNotIn("Kartika", r["months"], name)  # the lunar names live in "named" only

    def test_ingredients_carry_their_classical_basis(self):
        from core.utils.aahaar_foods import INGREDIENT_GROUPS, ingredient_rows
        rows = {x["name"]: x for g in INGREDIENT_GROUPS for x in ingredient_rows(g)}
        self.assertIn("Bael, unripe (kachcha bel)", rows)
        self.assertIn("doṣalaṃ", rows["Bael, ripe (bel)"]["note"])
        self.assertIn("Bhavaprakasha", rows["Clove (laung)"]["note"])

    def test_pdf_names_home_and_current_region(self):
        from core.pdf import aahaar_report
        from core.views.grahan_views import aahaar_context
        ctx = aahaar_context(date(2026, 11, 13), 19.076, 72.8777, "Asia/Kolkata", "Mumbai", region="up")
        self.assertEqual((ctx["my_region"], ctx["local_region"], ctx["ritu_name"]), ("up", "maharashtra", "Hemanta"))
        pdf = aahaar_report.build({"date": "2026-11-13", "lat": 19.076, "lon": 72.8777, "city": "Mumbai", "region": "up"},
                                  lang="en", licensee="T", email="t@example.com", order_ref="T1")
        self.assertTrue(pdf.startswith(b"%PDF"))


class SiteLaunchPagesTests(TestCase):
    """Contact form, articles, policies and FAQ needed for the payment-gateway website review."""

    def test_contact_form_saves_and_honeypot_drops_bots(self):
        from core.models import ContactMessage
        data = {"kind": "date", "name": "Asha", "email": "asha@example.com", "message": "Ekadashi differs in Pune."}
        res = self.client.post("/contact/", data)
        self.assertEqual(res.status_code, 302)
        self.assertEqual(ContactMessage.objects.get().kind, "date")
        self.client.post("/contact/", {**data, "website": "spam.example"})
        self.assertEqual(ContactMessage.objects.count(), 1)
        res = self.client.post("/contact/", {**data, "email": "nope"})
        self.assertEqual(res.status_code, 200)              # form shown again with the error

    def test_contact_mail_goes_to_owner_when_configured(self):
        from django.core import mail
        import threading
        with self.settings(CONTACT_EMAIL="owner@example.com", EMAIL_READY=True):
            self.client.post("/contact/", {"kind": "order", "name": "A", "email": "a@example.com",
                                           "order_ref": "VA-1", "message": "No download"})
            for t in threading.enumerate():
                if t.name == "contact-mail":
                    t.join(5)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].reply_to, ["a@example.com"])

    def test_contact_form_answers_even_when_mail_service_fails(self):
        import threading
        from unittest import mock
        from core.models import ContactMessage
        with self.settings(CONTACT_EMAIL="owner@example.com", EMAIL_READY=True), \
                mock.patch("django.core.mail.EmailMessage.send", side_effect=OSError("Network is unreachable")), \
                self.assertLogs("core.views.page_views", level="ERROR"):
            res = self.client.post("/contact/", {"kind": "feedback", "name": "B", "email": "b@example.com",
                                                 "message": "Hello"})
            for t in threading.enumerate():
                if t.name == "contact-mail":
                    t.join(5)
        self.assertEqual(res.status_code, 302)
        self.assertTrue(ContactMessage.objects.filter(email="b@example.com").exists())

    def test_signup_mail_failure_is_logged_not_a_server_error(self):
        from unittest import mock
        from django.test import RequestFactory
        from core.adapters import SafeMailAccountAdapter
        adapter = SafeMailAccountAdapter(RequestFactory().get("/"))
        with mock.patch("allauth.account.adapter.DefaultAccountAdapter.send_mail", side_effect=OSError("down")), \
                self.assertLogs("core.adapters", level="ERROR"):
            adapter.send_mail("account/email/email_confirmation", "x@example.com", {})

    def test_drafts_stay_hidden_until_published(self):
        from django.contrib.auth.models import User
        from core.models import Article
        a = Article.objects.create(title="Diwali 2026", slug="diwali-2026", summary="s", body="Hello\n\n- one\n- two")
        self.assertEqual(self.client.get("/blog/diwali-2026/").status_code, 404)
        self.assertNotContains(self.client.get("/blog/"), "Diwali 2026")
        staff = User.objects.create_user("s", "s@example.com", "pw", is_staff=True)
        self.client.force_login(staff)
        self.assertContains(self.client.get("/blog/diwali-2026/"), "Draft preview")
        a.status = "published"
        a.save()
        self.assertIsNotNone(a.published_at)
        self.client.logout()
        res = self.client.get("/blog/diwali-2026/")
        self.assertContains(res, "<li>one</li>", html=True)
        self.assertContains(self.client.get("/blog/"), "Diwali 2026")

    def test_body_formatter_escapes_html(self):
        from core.utils.articles import render_body
        html = render_body("## Title\n\n<script>x</script>")
        self.assertIn("<h2>Title</h2>", html)
        self.assertNotIn("<script>", html)

    def test_festival_drafts_are_made_once(self):
        from core.models import Article
        from core.utils.articles import draft_upcoming
        made = draft_upcoming(start=date(2026, 11, 13), days=10)
        self.assertTrue(made)
        self.assertTrue(all(a.status == "draft" and "[Owner:" in a.body for a in made))
        self.assertEqual(draft_upcoming(start=date(2026, 11, 13), days=10), [])
        self.assertEqual(Article.objects.count(), len(made))

    def test_policy_and_faq_pages(self):
        import json
        for url in ("/terms/", "/privacy/", "/refund-policy/", "/shipping-policy/", "/contact/", "/faq/", "/blog/"):
            self.assertEqual(self.client.get(url).status_code, 200, url)
        self.assertContains(self.client.get("/terms/"), "Grievance officer")
        html = self.client.get("/faq/").content.decode()
        blocks = [json.loads(x.split("</script>", 1)[0]) for x in html.split('type="application/ld+json">')[1:]]
        faq = next(b for b in blocks if b.get("@type") == "FAQPage")
        self.assertGreater(len(faq["mainEntity"]), 15)

    def test_panchang_page_is_not_branded_jyotish(self):
        html = self.client.get("/panchang/").content.decode()
        self.assertNotIn("Sthana", html)
        self.assertNotIn("Jyotish Panchanga", html)
        self.assertIn('class="two-col"', html)


class HindiSiteTests(TestCase):
    """The /hi/ site: Aahaar data, festival text and page chrome come out in Hindi."""

    def test_every_aahaar_string_has_hindi(self):
        from core.utils import aahaar as ah, aahaar_foods as foods
        from core.utils.aahaar_hi import missing
        gaps = set()
        for data in (ah.RITU, ah.MAAS, ah.VAAR, ah.DOSHA, ah.MEAL_RULES, ah.CLASSICAL_SOURCES, ah.DISCLAIMER,
                     ah.RITU_NAMES_NOTE, ah.PRECEDENCE, ah.TITHI_AVOID, ah.CHATURMAS, foods.AGE_GROUPS, foods.FITNESS,
                     foods.WORKOUT_TIMING, [{**r, "name": ""} for r in foods.REGIONS], [p[1] for p in ah.PAHARS]):
            missing(data, found=gaps)
        for group in foods.INGREDIENTS.values():
            missing([row[5] for row in group], found=gaps)
        self.assertEqual(sorted(gaps), [], "add these to core/utils/aahaar_hi_*.py")

    def test_festival_names_notes_and_rules_have_hindi(self):
        import re
        from core.utils import festival_calculations as fc
        from core.utils.festival_names_hi import hindi_name
        from core.utils.festival_text_hi import note_hi, rule_hi
        for f in fc.get_festivals_between(date(2026, 1, 1), date(2026, 12, 31)):
            for text in (hindi_name(f["name"]), note_hi(f["note"]), rule_hi(f["rule"])):
                english = re.sub(r"\d{1,2} \w{3} \d{4}, \d\d:\d\d [AP]M", "", text)
                self.assertNotRegex(english, r"[A-Za-z]{4,}", f["name"])

    def test_hindi_pages_render_in_hindi(self):
        for url in ("/hi/", "/hi/panchang/", "/hi/aahaar/", "/hi/festivals/2026/", "/hi/terms/", "/hi/how-it-works/"):
            res = self.client.get(url)
            self.assertEqual(res.status_code, 200, url)
            self.assertContains(res, '<html lang="hi">')
            self.assertContains(res, "Varanasi Panchang")         # the brand stays in English (owner's rule)
        self.assertContains(self.client.get("/hi/aahaar/"), "हेमन्त")

    def test_aahaar_guidance_in_hindi(self):
        from core.utils.aahaar import day_guidance
        g = day_guidance("Hemanta", "Kartika", "Shukla Chaturthi", "Friday", lang="hi")
        self.assertTrue(all("मूली" in c["text"] or "दाल" in c["text"] or "दही" in c["text"] for c in g["clashes"]))

    def test_kundali_pdf_for_a_birth_before_1900(self):
        from datetime import datetime
        import pytz
        from django.contrib.auth.models import User
        from core.models import Kundali
        from core.pdf import kundali_report
        from core.kundali_calculator import KundaliCalculator
        from core.view_kundali import save_dashas_to_database
        user = User.objects.create_user("old", "old@example.com", "pw-12345!")
        dt = pytz.timezone("Asia/Kolkata").localize(datetime(1869, 10, 2, 7, 12))
        data = KundaliCalculator(dt, 21.64, 69.6, 5.5).calculate_all_data()
        k = Kundali.objects.create(user=user, name="Old", birth_date=dt.replace(tzinfo=None), birth_place="Porbandar",
                                   birth_lat=21.64, birth_lon=69.6, birth_timezone="Asia/Kolkata",
                                   planetary_positions=data["d1_chart"], divisional_charts=data["divisional_charts"],
                                   houses=data["houses"], ascendant=data["ascendant"], dashas=data["structured_dashas"])
        save_dashas_to_database(k, data["structured_dashas"])
        pdf = kundali_report.build(k, lang="hi", licensee="T", email="t@example.com", order_ref="T1")
        self.assertTrue(pdf.startswith(b"%PDF"))


# ---------------------------------------------------------------------------
# Kundali yogas, nitya-yoga tyajya parts and Bhadra loka (2026-11-14)
# ---------------------------------------------------------------------------

class KundaliYogaTests(TestCase):
    @staticmethod
    def _find(signs, asc, lons=None):
        from core.utils import kundali_yogas as ky
        lons = lons or {p: s * 30 + 15 for p, s in signs.items()}
        return {y["key"]: y for y in ky.find_yogas(signs, lons, asc)}

    BASE = {"Sun": 0, "Moon": 3, "Mars": 1, "Mercury": 1, "Jupiter": 3, "Venus": 1, "Saturn": 4,
            "Rahu": 2, "Ketu": 8}

    def test_mahapurusha_needs_kendra_and_dignity(self):
        signs = dict(self.BASE, Mercury=5)          # Mercury exalted in Virgo
        self.assertIn("bhadra", self._find(signs, asc=5))       # Virgo Lagna: 1st house
        self.assertNotIn("bhadra", self._find(signs, asc=4))    # Leo Lagna: 2nd house

    def test_gaja_kesari_weak_when_jupiter_debilitated(self):
        y = self._find(dict(self.BASE, Moon=9, Jupiter=9), asc=0)["gaja_kesari"]
        self.assertEqual(y["strength"], "weak")
        self.assertIn("gaja_kesari", self._find(dict(self.BASE, Moon=0, Jupiter=3), asc=0))
        self.assertNotIn("gaja_kesari", self._find(dict(self.BASE, Moon=0, Jupiter=4), asc=0))

    def test_budha_aditya_skips_combust_mercury(self):
        signs = dict(self.BASE, Sun=0, Mercury=0)
        lons = {p: s * 30 + 15 for p, s in signs.items()}
        self.assertNotIn("budha_aditya", self._find(signs, 0, dict(lons, Sun=10, Mercury=20)))
        self.assertIn("budha_aditya", self._find(signs, 0, dict(lons, Sun=2, Mercury=28)))

    def test_raj_yoga_and_yogakaraka(self):
        # Taurus Lagna: Saturn rules 9 and 10; in Capricorn (9th) it is yogakaraka.
        found = self._find(dict(self.BASE, Saturn=9), asc=1)
        self.assertIn("yogakaraka", found)
        # Aries Lagna: Mars (1st lord) with Jupiter (9th lord) in one sign is a Raj yoga.
        self.assertIn("raj", self._find(dict(self.BASE, Mars=6, Jupiter=6), asc=0))

    def test_neecha_bhanga_and_shakata_cancel(self):
        # Sun debilitated in Libra, Venus (its sign lord) in a kendra from an Aries Lagna.
        self.assertIn("neecha_bhanga", self._find(dict(self.BASE, Sun=6, Venus=3), asc=0))
        # Moon 6th from Jupiter but in a kendra from the Lagna: Shakata cancelled.
        y = self._find(dict(self.BASE, Jupiter=10, Moon=3), asc=0)["shakata"]
        self.assertEqual(y["strength"], "cancelled")

    def test_yogas_name_their_planets_nature_and_strength(self):
        # Moon in Cancer, Saturn alone in Leo (next sign): Sunapha formed by a malefic -> "mixed"
        signs = dict(self.BASE, Moon=3, Jupiter=3, Saturn=4, Mars=1, Mercury=1, Venus=1)
        y = self._find(signs, asc=0)["sunapha"]
        self.assertEqual(y["strength"], "mixed")
        self.assertEqual(y["planets"], ["Saturn"])
        self.assertIn("malefic", y["reasons"][-1][0])
        self.assertTrue(y["strength_notes"])
        raj = self._find(dict(self.BASE, Mars=6, Jupiter=6), asc=0)["raj"]
        self.assertIn("Mars", raj["planets"])
        self.assertIn("Jupiter", raj["planets"])

    def test_sade_sati_matches_saturn_ingresses(self):
        # Moon in Capricorn: Sade Sati 2017-2025 (Saturn entered sidereal Capricorn 24 Jan 2020, Pisces 29 Mar 2025)
        from core.utils import shani
        rows = shani.lifetime(datetime(1990, 1, 1, 6, 0), 9)
        sade = [r for r in rows if r["key"] == "sade" and r["start"].year == 2017][0]
        self.assertEqual(sade["end"], date(2025, 3, 29))
        self.assertEqual(sade["phases"][1]["start"], date(2020, 1, 24))
        self.assertEqual({r["key"] for r in rows}, {"sade", "kantak", "ashtama"})

    def test_shani_guide_picks_life_stage_and_phase_lines(self):
        from core.utils import shani, shani_guide as G
        self.assertEqual(G.stage(10)[0][0], "Childhood (under 18)")
        self.assertEqual(G.stage(45)[0][0], "Middle years (35 to 59)")
        self.assertEqual(G.stage(85)[0][0], "Later years (60 and above)")
        rows = shani.lifetime(datetime(1990, 1, 1, 6, 0), 9)
        sade = [r for r in rows if r["key"] == "sade" and r["start"].year == 2017][0]
        self.assertEqual(len(G.touches(sade)), 3)
        kantak = [r for r in rows if r["key"] == "kantak"][0]
        self.assertIn("Kantak", G.touches(kantak)[0][0])

    def test_sagittarius_example_reads_like_a_full_analysis(self):
        # Sagittarius Lagna; Sun, Mercury (own sign, 8.7 deg from the Sun), Jupiter in Gemini (7th); Moon in Cancer;
        # Venus in Taurus (6th); Saturn and Rahu in Capricorn (2nd)
        from core.utils import kundali_yogas as ky
        lons = {"Sun": 75.0, "Moon": 100.0, "Mars": 340.0, "Mercury": 83.7, "Jupiter": 70.0, "Venus": 45.0,
                "Saturn": 285.0, "Rahu": 290.0, "Ketu": 110.0}
        signs = {k: int(v // 30) for k, v in lons.items()}
        found = {y["key"]: y for y in ky.find_yogas(signs, lons, 8)}
        self.assertEqual(set(found["dharma_karma"]["planets"]), {"Mercury", "Sun"})
        self.assertNotIn("Mercury [lord of the 7th house: partner, partnerships and 10th house: career, status] and "
                         "Sun", " ".join(r[0] for r in found["raj"]["reasons"]))
        dhana = " ".join(r[0] for r in found["dhana"]["reasons"])
        self.assertIn("Saturn, lord of the 2nd house", dhana)
        self.assertIn("Rahu in the same house", dhana)
        self.assertIn("sits in the 6th house", dhana)
        self.assertIn("also rules the 11th house", found["harsha"]["reasons"][1][0])
        self.assertEqual(found["bhadra"]["strength"], "mixed")
        self.assertTrue(found["sarala"] and found["anapha"] and found["vasi"])
        overview = " ".join(l[0] for l in ky.overview(signs, lons, 8, list(found.values())))
        self.assertIn("The Sun, Mercury and Jupiter gather in your 7th house", overview)
        self.assertIn("For career and status, the chart has Dharma-Karmadhipati Yoga", overview)
        self.assertIn("Saturn (own sign Capricorn, 2nd house)", overview)

    def test_twelve_houses_are_read_and_checked_in_their_varga(self):
        from core.utils import kundali_houses as kh
        lons = {"Sun": 75.0, "Moon": 100.0, "Mars": 340.0, "Mercury": 83.7, "Jupiter": 70.0, "Venus": 45.0,
                "Saturn": 285.0, "Rahu": 290.0, "Ketu": 110.0}
        signs = {k: int(v // 30) for k, v in lons.items()}
        hs = kh.houses(signs, lons, 8, asc_lon=250.0)
        self.assertEqual([h["house"] for h in hs], list(range(1, 13)))
        # 7th house: Gemini, lord Mercury sitting in it, confirmed in the D9 marriage chart
        seventh = hs[6]
        self.assertEqual(seventh["lord"][0], "Mercury")
        self.assertIn("Mercury sits right here", seventh["text"][0])
        self.assertIn("Navamsha (D9), the chart for marriage", seventh["varga"][0])
        self.assertIn("नवमांश (D9)", seventh["varga"][1])
        self.assertIn("Dashamsha (D10)", hs[9]["varga"][0])
        self.assertIn("Saptamsha (D7)", hs[4]["varga"][0])
        for h in hs:
            self.assertIn(h["verdict"], ("strong", "good", "mixed", "care"))
            self.assertTrue(h["text"][1])

    def test_bhadra_yoga_text_is_not_vishti(self):
        from core.utils.kundali_yogas import INFO
        self.assertIn("Vishti", INFO["bhadra"][2][0])


class NityaYogaAndBhadraTests(TestCase):
    VARANASI = (25.3176, 82.9739, "Asia/Kolkata")

    def test_tyajya_parts(self):
        from datetime import datetime as dt
        from core.utils import muhurat as mu
        s, e = dt(2026, 1, 1, 6, 0), dt(2026, 1, 2, 6, 0)
        seg = {"yoga_start": s, "yoga_end": e}
        self.assertEqual(mu.yoga_tyajya(dict(seg, yoga="Shoola")), (s, s + timedelta(hours=2)))
        self.assertEqual(mu.yoga_tyajya(dict(seg, yoga="Parigha")), (s, s + timedelta(hours=12)))
        self.assertEqual(mu.yoga_tyajya(dict(seg, yoga="Vaidhriti")), (s, e))
        self.assertIsNone(mu.yoga_tyajya(dict(seg, yoga="Siddhi")))

    def test_no_window_inside_a_tyajya_part(self):
        from core.utils import muhurat as mu
        start, end = date(2026, 11, 1), date(2026, 12, 31)
        days = mu.day_segments(start, end, *self.VARANASI)
        bad = [mu.yoga_tyajya(s) for d in days for s in d["segments"]]
        bad = [b for b in bad if b]
        for purpose in ("buy", "gold", "vehicle", "griha-pravesh", "mundan"):
            if purpose not in mu.PURPOSES:
                continue
            for w in mu.find_muhurats(purpose, start, end, *self.VARANASI, days=days):
                self.assertFalse(any(w["start"] < b1 and w["end"] > b0 for b0, b1 in bad), (purpose, w))

    def test_bhadra_named_by_loka(self):
        from core.utils import muhurat as mu
        self.assertEqual({mu.BHADRA_LOKA[s] for s in (3, 4, 10, 11)}, {"mrityu"})
        g = mu.day_guidance(date(2026, 11, 17), *self.VARANASI)
        keys = [c["key"] for c in g["cautions"]]
        self.assertIn("Bhadra on earth (Mrityu lok)", keys)
        self.assertIn("Bhadra in Patala lok", keys)


class StressFindingsTests(TestCase):
    """Bugs found by the 2026-11-14 load test."""

    def test_old_create_url_saves_a_kundali(self):
        from core.models import DashaPeriod, Kundali
        u = User.objects.create_user("st", "st@example.com", "x-pass-12345")
        self.client.force_login(u)
        body = dict(name="A", birth_date="1990-05-17", birth_time="10:30", birth_place="Varanasi", lat=25.3, lon=82.9,
                    timezone="Asia/Kolkata")
        res = self.client.post("/kundali/create", body)
        self.assertEqual(res.status_code, 302)
        k = Kundali.objects.get(user=u)
        self.assertEqual(DashaPeriod.objects.filter(kundali=k, dasha_type="mahadasha").count(), 9)
        self.assertGreater(DashaPeriod.objects.filter(kundali=k, dasha_type="antardasha").count(), 9)

    def test_throttle_counter_keeps_its_own_timeout(self):
        from django.core.cache import cache
        from core.views.user_views import bump
        cache.clear()
        for _ in range(3):
            n = bump("throttle:test", 60)
        self.assertEqual(n, 3)
        if hasattr(cache, "_expire_info"):
            import time
            self.assertLess(cache._expire_info[cache.make_key("throttle:test")] - time.time(), 61)


class BirthTimeRoundTripTests(TestCase):
    """Birth details must come back from the database exactly as entered (local civil time + zone), on SQLite and on
    PostgreSQL (whose session runs in UTC on hosted servers), and the charts built from them must not move."""
    CASES = [
        # (place, lat, lon, date, time, expected zone)
        ("Varanasi", 25.3176, 82.9739, "1990-05-17", "10:30", "Asia/Kolkata"),
        ("Varanasi midnight", 25.3176, 82.9739, "2000-01-01", "00:00", "Asia/Kolkata"),
        ("Varanasi 23:59", 25.3176, 82.9739, "1999-12-31", "23:59", "Asia/Kolkata"),
        ("New York", 40.7128, -74.0060, "1985-07-04", "21:15", "America/New_York"),
        ("London winter", 51.5072, -0.1276, "1975-01-15", "00:05", "Europe/London"),
        ("Sydney", -33.8688, 151.2093, "2010-03-01", "05:45", "Australia/Sydney"),
    ]

    def test_round_trip_and_chart(self):
        import pytz
        from core.kundali_calculator import KundaliCalculator
        from core.models import Kundali
        from core.pdf import kundali_report
        u = User.objects.create_user("rt", "rt@example.com", "x-pass-12345")
        self.client.force_login(u)
        for place, lat, lon, d, t, zone in self.CASES:
            with self.subTest(place):
                res = self.client.post("/kundali/generate", dict(name=place, birth_date=d, birth_time=t,
                                                                  birth_place=place, lat=lat, lon=lon,
                                                                  timezone="Asia/Kolkata"))
                self.assertEqual(res.status_code, 302)
                k = Kundali.objects.get(user=u, name=place)       # fresh read from the database
                self.assertEqual(k.birth_timezone, zone)
                self.assertEqual(k.birth_date.replace(tzinfo=None), datetime.strptime(f"{d} {t}", "%Y-%m-%d %H:%M"))
                local = pytz.timezone(zone).localize(datetime.strptime(f"{d} {t}", "%Y-%m-%d %H:%M"))
                direct = KundaliCalculator(local, lat, lon, local.utcoffset().total_seconds() / 3600).calculate_all_data()
                moon_direct = direct["d1_chart"]["Moon"]["longitude_sidereal"]
                self.assertAlmostEqual(k.planetary_positions["Moon"]["longitude_sidereal"], moon_direct, places=6)
                data = kundali_report.collect(k, local)               # what the PDF uses
                self.assertAlmostEqual(data["planets"]["Moon"]["lon"], moon_direct, places=6)
                self.assertEqual(data["birth"].utcoffset(), local.utcoffset())
        pdf = kundali_report.build(Kundali.objects.get(user=u, name="Varanasi midnight"), lang="en",
                                   licensee="T", email="t@example.com", order_ref="RT1")
        self.assertTrue(pdf.startswith(b"%PDF"))


class PdfBuildSlotTests(TestCase):
    def test_simultaneous_downloads_build_once(self):
        import tempfile, threading, time as _t
        from types import SimpleNamespace
        from core.utils import pdf_store
        calls = []

        def slow_build():
            calls.append(1)
            _t.sleep(0.5)
            return b"%PDF-test"
        from unittest import mock
        from django.core.files.storage import FileSystemStorage
        order = SimpleNamespace(ref="SLOT1", created_at=datetime(2026, 11, 14))
        with tempfile.TemporaryDirectory() as d, mock.patch.object(pdf_store, "_storage",
                                                                    lambda: FileSystemStorage(location=d)):
            out = []
            ths = [threading.Thread(target=lambda: out.append(pdf_store.get_or_build(order, "en", slow_build)))
                   for _ in range(4)]
            [t.start() for t in ths]
            [t.join() for t in ths]
        self.assertEqual(len(calls), 1)
        self.assertEqual(out, [b"%PDF-test"] * 4)


class DailyJobTests(TestCase):
    def test_daily_clears_expired_sessions_and_is_safe_to_repeat(self):
        from django.contrib.sessions.models import Session
        from django.core.management import call_command
        from django.utils import timezone
        Session.objects.create(session_key="old" * 10, session_data="x", expire_date=timezone.now() - timedelta(days=1))
        Session.objects.create(session_key="new" * 10, session_data="x", expire_date=timezone.now() + timedelta(days=1))
        from unittest import mock
        from core.utils import grahan as gr
        with mock.patch.object(gr, "globe_data") as globe:
            call_command("daily", stdout=__import__("io").StringIO())
            call_command("daily", stdout=__import__("io").StringIO())
        self.assertEqual(list(Session.objects.values_list("session_key", flat=True)), ["new" * 10])
        self.assertTrue(globe.called)       # grahan globe cache is refilled nightly, so no visitor waits for it

    def test_web_purge_runs_once_a_day_across_workers(self):
        from unittest import mock
        from django.core.cache import cache
        from core.utils import pdf_store
        cache.clear()
        with mock.patch.object(pdf_store, "purge_expired", return_value=(0, 0)) as purge:
            self.assertTrue(pdf_store.run_daily_purge())
            self.assertFalse(pdf_store.run_daily_purge())       # another worker, same day: skipped
        self.assertEqual(purge.call_count, 1)

    def test_web_purge_failure_lets_a_later_check_retry(self):
        from unittest import mock
        from django.core.cache import cache
        from core.utils import pdf_store
        cache.clear()
        with mock.patch.object(pdf_store, "purge_expired", side_effect=OSError("volume gone")), \
                self.assertLogs("core.utils.pdf_store", level="ERROR"):
            self.assertFalse(pdf_store.run_daily_purge())
        with mock.patch.object(pdf_store, "purge_expired", return_value=(1, 10)) as purge:
            self.assertTrue(pdf_store.run_daily_purge())
        self.assertEqual(purge.call_count, 1)

    def test_request_hook_starts_at_most_one_check_an_hour(self):
        from unittest import mock
        from core.utils import pdf_store
        with mock.patch.object(pdf_store, "_next_purge_check", 0.0), \
                mock.patch.object(pdf_store.threading, "Thread") as thread:
            for _ in range(50):
                pdf_store.maybe_purge_in_background()
        self.assertEqual(thread.call_count, 1)
        thread.return_value.start.assert_called_once()




@override_settings(DEBUG=False, RAZORPAY_KEY_ID="rzp_test_x", RAZORPAY_KEY_SECRET="s", SECURE_SSL_REDIRECT=False,
                   RAZORPAY_WEBHOOK_SECRET="whsec")
class StaffAndAdminOrderTests(TestCase):
    def _post(self, user, gateway):
        k = _kundali(user)
        self.client.force_login(user)
        return k, self.client.post(f"/pay/kundali/{k.id}/", {"name": "N", "email": "n@example.com", "lang": "en",
                                                             "gateway": gateway})

    def _order(self, status="created", gateway="razorpay"):
        from core.models import Purchase
        buyer = User.objects.create_user(f"b{Purchase.objects.count()}", "b@example.com", "x-pass-12345")
        return Purchase.objects.create(product="kundali_pdf", user=buyer, kundali=_kundali(buyer), currency="INR",
                                       amount=25000, gateway=gateway, gateway_order_id="order_1", status=status,
                                       gateway_payment_id="pay_1" if status == "paid" else "",
                                       buyer_name="B", buyer_email="b@example.com")

    def _admin(self):
        from django.conf import settings
        self.client.force_login(User.objects.create_superuser("root", "root@example.com", "x-pass-12345"))
        return f"/{settings.ADMIN_URL}core/purchase/"

    def test_only_the_owner_gets_a_free_copy(self):
        from core.models import Purchase
        owner = User.objects.create_superuser("boss", "boss@example.com", "x-pass-12345")
        k, res = self._post(owner, "comp")
        p = Purchase.objects.get(kundali=k)
        self.assertRedirects(res, f"/pay/order/{p.token}/", fetch_redirect_response=False)
        self.assertEqual((p.status, p.amount, p.gateway), ("paid", 0, "comp"))
        for name, staff in (("helper", True), ("buyer", False)):        # plain staff and customers: refused
            u = User.objects.create_user(name, f"{name}@example.com", "x-pass-12345", is_staff=staff)
            k2, res2 = self._post(u, "comp")
            self.assertEqual(res2.status_code, 400)
            self.assertFalse(Purchase.objects.filter(kundali=k2).exists())
            self.assertNotContains(self.client.get(f"/pay/kundali/{k2.id}/"), 'value="comp"')

    def test_owner_copy_is_preselected_and_has_no_download_limit(self):
        from core.models import Purchase
        from core.utils import payments as pay
        from django.utils import timezone
        owner = User.objects.create_superuser("boss2", "boss2@example.com", "x-pass-12345")
        k = _kundali(owner)
        self.client.force_login(owner)
        page = self.client.get(f"/pay/kundali/{k.id}/").content.decode()
        self.assertIn('value="comp" checked', page)                                  # pre-selected
        p = Purchase.objects.create(product="kundali_pdf", user=owner, kundali=k, currency="INR", amount=0,
                                    gateway="comp", status="paid", paid_at=timezone.now() - timedelta(days=90),
                                    download_count=pay.DOWNLOAD_LIMIT + 5, buyer_name="B", buyer_email="b@example.com")
        from core.views.payment_views import _download_state
        self.assertEqual(_download_state(p), "ok")

    def test_confirm_needs_a_reason_and_the_gateway(self):
        from unittest import mock
        from django.contrib.admin.models import LogEntry
        p, url = self._order(), self._admin()
        page = self.client.post(url, {"action": "confirm_paid", "_selected_action": [p.pk]})
        self.assertContains(page, "Nothing can be marked paid by hand")         # asks first, changes nothing
        p.refresh_from_db()
        self.assertEqual(p.status, "created")
        with mock.patch("core.utils.payments.gateway_verify_paid", return_value=None):    # gateway: not captured
            self.client.post(url, {"action": "confirm_paid", "_selected_action": [p.pk], "apply": "1",
                                   "reason": "customer says paid"})
        p.refresh_from_db()
        self.assertEqual(p.status, "created")
        with mock.patch("core.utils.payments.gateway_verify_paid", return_value=("pay_9", 100, "INR")):  # wrong amount
            self.client.post(url, {"action": "confirm_paid", "_selected_action": [p.pk], "apply": "1",
                                   "reason": "customer says paid"})
        p.refresh_from_db()
        self.assertEqual(p.status, "created")
        with mock.patch("core.utils.payments.gateway_verify_paid", return_value=("pay_9", 25000, "INR")):
            self.client.post(url, {"action": "confirm_paid", "_selected_action": [p.pk], "apply": "1",
                                   "reason": "email from buyer 14 Nov"})
        p.refresh_from_db()
        self.assertEqual((p.status, p.gateway_payment_id), ("paid", "pay_9"))
        entry = LogEntry.objects.get(object_id=str(p.pk))
        self.assertEqual(entry.user.username, "root")
        self.assertIn("email from buyer 14 Nov", entry.get_change_message())

    def test_refund_needs_refund_id_and_a_real_gateway_refund(self):
        from unittest import mock
        p, url = self._order(status="paid"), self._admin()
        body = {"action": "mark_refunded", "_selected_action": [p.pk], "apply": "1", "reason": "charged twice"}
        self.assertContains(self.client.post(url, body), "refund id")          # no refund id: form again
        with mock.patch("core.utils.payments.razorpay_refunded", return_value=False):
            self.client.post(url, dict(body, refund_ref="rfnd_1"))
        p.refresh_from_db()
        self.assertEqual(p.status, "paid")                                      # Razorpay shows no refund yet
        with mock.patch("core.utils.payments.razorpay_refunded", return_value=True):
            self.client.post(url, dict(body, refund_ref="rfnd_1"))
        p.refresh_from_db()
        self.assertEqual(p.status, "refunded")

    def test_repeated_webhooks_do_not_duplicate(self):
        import hashlib, hmac, json as _json
        from core.models import Purchase
        p = self._order()
        body = _json.dumps({"event": "payment.captured", "payload": {"payment": {"entity": {
            "id": "pay_5", "order_id": "order_1", "amount": 25000, "currency": "INR"}}}}).encode()
        sig = hmac.new(b"whsec", body, hashlib.sha256).hexdigest()
        for _ in range(3):
            self.client.post("/pay/webhook/razorpay/", body, content_type="application/json",
                             HTTP_X_RAZORPAY_SIGNATURE=sig)
        p.refresh_from_db()
        first_paid = p.paid_at
        self.client.post("/pay/webhook/razorpay/", body, content_type="application/json", HTTP_X_RAZORPAY_SIGNATURE=sig)
        p.refresh_from_db()
        self.assertEqual((p.status, Purchase.objects.count(), p.paid_at), ("paid", 1, first_paid))


@override_settings(DEBUG=False, ADMINS=[("Owner", "owner@example.com")])
class CrashReportPrivacyTests(TestCase):
    def test_crash_email_has_no_personal_data(self):
        import logging
        from django.core import mail
        from django.test import RequestFactory
        req = RequestFactory().post("/kundali/generate", {"name": "Asha Verma", "birth_date": "1990-05-17",
                                                          "lat": "25.3176", "email": "asha@example.com"})
        req.COOKIES["sessionid"] = "s3ss10nk3yvalue"
        req.META["HTTP_X_FORWARDED_FOR"] = "203.0.113.9"
        birth_place = "Varanasi-secret-place"       # a local variable in the crashing frame
        try:
            raise ValueError("boom")
        except ValueError:
            logging.getLogger("django.request").error("Internal Server Error: /kundali/generate", exc_info=True,
                                                      extra={"status_code": 500, "request": req})
        self.assertEqual(len(mail.outbox), 1)
        body = mail.outbox[0].body
        self.assertIn("ValueError", body)                                        # still useful for fixing
        for secret in ("Asha Verma", "1990-05-17", "asha@example.com", "s3ss10nk3yvalue", "203.0.113.9",
                       birth_place):
            self.assertNotIn(secret, body)


class KundaliSearchPagesTests(TestCase):
    """Kundali Milan and Janam Kundali pages are readable by search engines, in English and Hindi."""

    def test_old_compatibility_address_redirects_permanently(self):
        self.assertRedirects(self.client.get("/compatibility/"), "/kundali-milan/", status_code=301)
        self.assertRedirects(self.client.get("/hi/compatibility/"), "/hi/kundali-milan/", status_code=301)

    def test_milan_page_has_reading_text_and_faq_in_both_languages(self):
        en = self.client.get("/kundali-milan/").content.decode()
        self.assertIn('"FAQPage"', en)
        self.assertIn("How Many Gunas Should Match?", en)
        hi = self.client.get("/hi/kundali-milan/").content.decode()
        self.assertIn("कुंडली मिलान", hi)
        self.assertIn("आठ कूट और उनके 36 गुण", hi)

    def test_create_kundali_form_is_open_to_everyone(self):
        page = self.client.get("/kundali/create").content.decode()
        self.assertIn('"FAQPage"', page)
        self.assertIn('name="birth_date"', page)
        self.assertIn("1942", page)

    BIRTH = {"name": "Guest", "birth_date": "1943-06-01", "birth_time": "10:30", "birth_place": "Varanasi",
             "lat": "25.3176", "lon": "82.9739", "timezone": "Asia/Kolkata"}

    def test_guest_can_make_and_see_a_kundali_and_claims_it_on_sign_in(self):
        from django.contrib.auth import get_user_model
        from core.models import Kundali
        r = self.client.post("/kundali/generate", self.BIRTH)
        self.assertEqual(r.status_code, 302)
        k = Kundali.objects.get()
        self.assertIsNone(k.user)
        self.assertEqual(self.client.get(r["Location"]).status_code, 200)
        # war time: 10:30 in Varanasi on 1 June 1943 was UTC+6:30 (04:00 UTC); the Moon was then at ~26.1° sidereal
        # Aries, and would be ~26.6° had the usual +5:30 been used.
        self.assertAlmostEqual(k.planetary_positions["Moon"]["longitude_sidereal"], 26.1, delta=0.15)
        self.assertEqual(self.client_class().get(r["Location"]).status_code, 404)   # another browser cannot see it
        user = get_user_model().objects.create_user("claimer", password="x" * 12)
        self.client.login(username="claimer", password="x" * 12)
        k.refresh_from_db()
        self.assertEqual(k.user, user)
        self.assertEqual(self.client.get(r["Location"]).status_code, 200)

    def test_old_guest_kundalis_are_purged(self):
        from datetime import timedelta
        from django.utils import timezone
        from core.models import Kundali
        from core.view_kundali import purge_guest_kundalis
        self.client.post("/kundali/generate", self.BIRTH)
        Kundali.objects.update(created_at=timezone.now() - timedelta(days=31))
        self.assertGreaterEqual(purge_guest_kundalis(), 1)
        self.assertFalse(Kundali.objects.exists())

    def test_sitemap_lists_hindi_pages_and_kundali(self):
        xml = self.client.get("/sitemap-static.xml").content.decode()
        for path in ("/kundali-milan/", "/hi/kundali-milan/", "/kundali/create", "/hi/kundali/create"):
            self.assertIn(path + "</loc>", xml)
        self.assertIn('hreflang="hi"', xml)

    def test_sitemap_index_lastmod_has_timezone(self):
        """Search Console rejects a <lastmod> time without an offset ("Invalid date")."""
        import re
        from core.models import Article
        Article.objects.create(title="T", slug="t", summary="s", body="b", status="published")
        xml = self.client.get("/sitemap.xml").content.decode()
        stamps = re.findall(r"<lastmod>([^<]+)</lastmod>", xml)
        self.assertTrue(stamps)
        for s in stamps:
            self.assertRegex(s, r"^\d{4}-\d{2}-\d{2}(T\d{2}:\d{2}:\d{2}(\.\d+)?([+-]\d{2}:\d{2}|Z))?$")


class KundaliMilanHindiTests(TestCase):
    """On /hi/ the whole milan report is Hindi; new English text in the report fails here until it gets Hindi."""

    def setUp(self):
        from core.models import City
        for gid, name, lat, lon in ((1253405, "Varanasi", 25.3176, 82.9739), (1273294, "Delhi", 28.6519, 77.2315)):
            City.objects.create(geoname_id=gid, name=name, ascii_name=name, search_name=name.lower(), state="",
                                country="India", country_code="IN", latitude=lat, longitude=lon,
                                timezone="Asia/Kolkata", population=1000000, slug=name.lower())

    def _post(self, url, body, n):
        import json
        ip = f"10.20.{n // 200}.{n % 200 + 1}"
        return self.client.post(url, json.dumps(body), content_type="application/json", REMOTE_ADDR=ip,
                                HTTP_X_FORWARDED_FOR=ip).json()

    def test_hindi_report_has_no_english_left(self):
        import random
        import re
        from core.utils import milan_hi
        rnd = random.Random(5)
        english = set()

        def walk(node):
            if isinstance(node, dict):
                for k, v in node.items():
                    if k not in milan_hi._KEEP:
                        walk(v)
            elif isinstance(node, list):
                for v in node:
                    walk(v)
            elif isinstance(node, str) and re.search(r"[A-Za-z]{3,}", node):
                english.add(node)

        for i in range(40):
            day = lambda: f"{rnd.randint(1955, 2005)}-{rnd.randint(1, 12):02d}-{rnd.randint(1, 28):02d}"
            hm = lambda: f"{rnd.randint(0, 23):02d}:{rnd.randint(0, 59):02d}"
            report = self._post("/hi/compatibility/calculate/", {
                "person1_name": "A", "person1_birth_date": day(), "person1_birth_time": hm(), "person1_birth_place": "Varanasi",
                "person2_name": "B", "person2_birth_date": day(), "person2_birth_time": hm(), "person2_birth_place": "Delhi"}, i)
            self.assertTrue(report["success"])
            walk(report)
        for i, name in enumerate(["Ram", "Sita", "Govind", "Meera"]):
            walk(self._post("/hi/compatibility/calculate/", {"mode": "name", "person1_name": name, "person2_name": "Priya"}, 300 + i))
        self.assertEqual(english, set())
        self.assertEqual(milan_hi.untranslated(), set())

    def test_english_report_stays_english(self):
        report = self._post("/compatibility/calculate/", {
            "person1_name": "A", "person1_birth_date": "1990-05-01", "person1_birth_time": "10:00", "person1_birth_place": "Varanasi",
            "person2_name": "B", "person2_birth_date": "1992-08-15", "person2_birth_time": "18:30", "person2_birth_place": "Delhi"}, 400)
        self.assertIn(report["ashtakoot"]["match_status"], ("excellent", "good", "average", "poor"))
        self.assertEqual(report["person1"]["planets"]["Moon"]["planet"], "Moon")

    def test_hindi_page_posts_to_hindi_address_with_hindi_labels(self):
        page = self.client.get("/hi/kundali-milan/").content.decode()
        self.assertIn("fetch('/hi/compatibility/calculate/'", page)
        self.assertIn('id="milan-labels"', page)


class RobotsAiAgentsTests(TestCase):
    def test_ai_assistants_may_fetch_but_ai_crawlers_are_kept_out(self):
        txt = self.client.get("/robots.txt").content.decode()
        groups = [g for g in txt.split("\n\n") if g.strip()]
        users = next(g for g in groups if "User-agent: ChatGPT-User" in g)
        self.assertIn("User-agent: Claude-User", users)
        self.assertNotIn("Disallow: /\n", users + "\n")
        self.assertIn("Disallow: /admin/", users)
        bots = next(g for g in groups if "User-agent: GPTBot" in g)
        for ua in ("ClaudeBot", "OAI-SearchBot", "Claude-SearchBot", "DeepSeekBot"):
            self.assertIn(f"User-agent: {ua}", bots)
        self.assertIn("Disallow: /", bots)


class MarkdownArticleTests(TestCase):
    """articles/*.md: the top block becomes meta fields (never page text), FAQ becomes FAQPage, muhurat pages link back."""

    MD = """---
seo_title: "Short SEO title"
meta_description: "The search snippet."
slug: test-article
h1: "The Long Page Heading"
primary_keyword: "kw one"
secondary_keywords:
  - kw two
publish_date: 2026-11-19
faq_schema: true   # mark up the FAQ
---

# The Long Page Heading

Intro with a [Vivah Muhurat](/shubh-muhurat/vivah/2026/) link and a <b>tag</b>.

| A | B |
|---|---|
| 1 | 2 |

- [ ] Tick me

## Frequently Asked Questions (FAQs)

### 1. Is it **true**?

Yes, see the [panchang](/panchang/).

## Conclusion

Done.
"""

    def _import(self, today):
        import tempfile
        from pathlib import Path
        from core.utils.articles import import_article_files
        with tempfile.TemporaryDirectory() as d:
            Path(d, "x.md").write_text(self.MD, encoding="utf-8")
            return import_article_files(d, today=today)[0]

    def test_author_byline_and_structured_data(self):
        import json
        self.MD = self.MD.replace("faq_schema: true", 'author: "Asha Verma"\nfaq_schema: true')
        a = self._import(date(2026, 11, 20))
        self.assertEqual(a.author, "Asha Verma")
        html = self.client.get("/blog/test-article/").content.decode()
        self.assertIn('class="article-byline"', html)
        self.assertIn("Asha Verma", html)
        lds = [json.loads(m) for m in __import__("re").findall(r'<script[^>]*type="application/ld\+json"[^>]*>(.*?)</script>', html, 16)]
        art = next(x for x in lds if x.get("@type") == "Article")
        self.assertEqual(art["author"], {"@type": "Person", "name": "Asha Verma"})

    def test_no_author_no_byline(self):
        self._import(date(2026, 11, 20))
        self.assertNotIn('class="article-byline"', self.client.get("/blog/test-article/").content.decode())

    def test_waits_for_publish_date(self):
        self.assertEqual(self._import(date(2026, 11, 18)).status, "draft")
        self.assertEqual(self.client.get("/blog/test-article/").status_code, 404)

    def test_page_meta_faq_and_links(self):
        import json
        import re
        a = self._import(date(2026, 11, 19))
        self.assertEqual((a.status, a.title, a.seo_title, a.keywords), ("published", "The Long Page Heading",
                                                                       "Short SEO title", "kw one, kw two"))
        self.assertEqual(a.faq, [["Is it true?", "Yes, see the panchang."]])
        self.assertEqual(a.muhurat_purposes, ["vivah"])
        html = self.client.get("/blog/test-article/").content.decode()
        self.assertIn("<title>Short SEO title |", html)
        self.assertIn('content="The search snippet."', html)
        self.assertNotIn("faq_schema", html)
        self.assertNotIn("primary_keyword", html)
        self.assertEqual(html.count("The Long Page Heading</h1>"), 1)      # the file's own '# ' line is not repeated
        self.assertIn("<table>", html)
        self.assertIn("\u2610 Tick me", html)
        blocks = [json.loads(b) for b in re.findall(r'application/ld\+json">(.*?)</script>', html, re.S)]
        faq = next(b for b in blocks if b["@type"] == "FAQPage")
        self.assertEqual(faq["mainEntity"][0]["name"], "Is it true?")
        back = self.client.get("/shubh-muhurat/vivah/2026/").content.decode()
        self.assertIn('href="/blog/test-article/"', back)


class SanskarMuhuratTests(TestCase):
    """Griha pravesh and the sanskars: their own blackouts, Uttarayana for upanayan, pages in English and Hindi."""
    VARANASI = (25.3176, 82.9739, "Asia/Kolkata")
    KEYS = ("griha-pravesh", "mundan", "namkaran", "annaprashan", "upanayan")

    def test_ceremonies_wait_through_chaturmas_and_kharmas(self):
        from core.utils import muhurat as mu
        start, end = date(2026, 1, 1), date(2026, 12, 31)
        blocked = [b for b in mu.blocked_periods(start, end, "sanskar", *self.VARANASI)
                   if b[2] in ("Chaturmas", "Kharmas")]
        self.assertTrue(any(b[2] == "Chaturmas" for b in blocked))
        for key in self.KEYS:
            for d in mu.muhurat_dates(key, start, end, *self.VARANASI):
                self.assertFalse(any(b[0] <= d["date"] <= b[1] for b in blocked), (key, d["date"]))

    def test_upanayan_only_in_uttarayana(self):
        from core.utils import muhurat as mu
        self.assertEqual(mu.muhurat_dates("upanayan", date(2026, 7, 20), date(2027, 1, 14), *self.VARANASI), [])
        self.assertTrue(mu.muhurat_dates("upanayan", date(2027, 1, 15), date(2027, 6, 30), *self.VARANASI))

    def test_pages_and_hub_links(self):
        hub = self.client.get("/shubh-muhurat/").content.decode()
        for key in self.KEYS:
            self.assertIn(f"/shubh-muhurat/{key}/", hub)
            self.assertEqual(self.client.get(f"/shubh-muhurat/{key}/2027/").status_code, 200)
        hi = self.client.get("/hi/shubh-muhurat/griha-pravesh/2027/").content.decode()
        self.assertIn("गृह प्रवेश", hi)

    def test_griha_pravesh_only_first_half_of_dhanishta(self):
        """Owner's acharya: Dhanishta's second half (Moon in Kumbha) is Panchak, so no griha pravesh then."""
        from core.utils import muhurat as mu
        from core.utils.constants import NAKSHATRA_NAMES
        self.assertNotIn(NAKSHATRA_NAMES.index("Shatabhisha"), mu.PURPOSES["griha-pravesh"]["nakshatras"])   # all Panchak
        start, end = date(2027, 1, 1), date(2028, 12, 31)
        days = mu.day_segments(start, end, *self.VARANASI)
        kumbha_dhanishta = [(s["start"], s["end"]) for d in days for s in d["segments"]
                            if s["nak_name"] == "Dhanishta" and s["moon_sign"] == 10]
        self.assertTrue(kumbha_dhanishta)
        for w in mu.find_muhurats("griha-pravesh", start, end, *self.VARANASI, days=days):
            self.assertFalse(any(w["start"] < b and w["end"] > a for a, b in kumbha_dhanishta), w)


class AajKaPanchangTests(TestCase):
    """/aaj-ka-panchang/: stored once a day (05:30 IST job), stamped with the real time it was computed."""

    def test_muhurat_rahu_kaal_matches_the_panchang(self):
        # muhurat.RAHU_KAAL_PART once counted from 0 and then subtracted 1, putting Rahu Kaal an eighth too early.
        import pytz
        from datetime import datetime, timedelta as td
        from core.utils import muhurat as mu
        from core.utils.astro_calculations import get_panchang
        lat, lon, tz = 28.6139, 77.2090, "Asia/Kolkata"
        for i in range(7):                                  # one of each weekday
            d = date(2026, 11, 22) + td(days=i)
            day = mu.day_segments(d, d, lat, lon, tz)[0]
            p = get_panchang(target_date=pytz.timezone(tz).localize(datetime.combine(d, datetime.min.time()) + td(hours=12)),
                             lat=lat, lon=lon, timezone_str=tz, city_name="Delhi")
            self.assertEqual(day["rahu_kaal"][0].strftime("%H:%M")[:4], p["rahukaalstart"][:4], d)

    def test_page_in_both_languages_with_the_stored_time(self):
        from datetime import datetime
        from unittest import mock
        import pytz
        from django.core.cache import cache
        from core.utils import aaj_panchang as ap
        cache.clear()
        at = pytz.utc.localize(datetime(2026, 11, 25, 0, 0, 30))          # 05:30 IST
        snap = ap.build(date(2026, 11, 25), now=at)
        with mock.patch.object(ap, "today_ist", return_value=date(2026, 11, 25)):
            res = self.client.get("/aaj-ka-panchang/")
            hi = self.client.get("/hi/aaj-ka-panchang/")
        self.assertEqual(snap["date"], date(2026, 11, 25))
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, "Aaj Ka Panchang 25 November 2026")
        self.assertContains(res, "25 November 2026, 05:30 IST")
        self.assertContains(res, '"dateModified":"2026-11-25T05:30:30+05:30"')
        self.assertEqual(res["Last-Modified"], "Wed, 25 Nov 2026 00:00:30 GMT")
        for text in ("Varanasi", "Delhi", "Rahu Kaal", "Gulika Kaal", "Disha Shool", "Kharmas", "Sade Sati", "/kundali/create"):
            self.assertContains(res, text)
        self.assertNotContains(res, "Choghadiya")
        self.assertContains(hi, "आज का पंचांग 25 नवम्बर 2026")
        self.assertContains(hi, "साढ़े साती")

    def test_visitors_get_the_stored_page_not_a_new_build(self):
        from unittest import mock
        from django.core.cache import cache
        from core.utils import aaj_panchang as ap
        cache.clear()
        first = ap.today_snapshot()
        with mock.patch.object(ap, "build") as build:
            self.assertEqual(ap.today_snapshot()["computed_at"], first["computed_at"])
        build.assert_not_called()

    def test_shani_rows_and_unfavourable_periods(self):
        from core.utils import aaj_panchang as ap
        rows = ap._shani(date(2026, 11, 25))
        self.assertEqual({(r["sign"], r["key"]) for r in rows},
                         {("Mesh", "sade"), ("Kumbh", "sade"), ("Meen", "sade"), ("Simha", "ashtama"), ("Dhanu", "kantak")})
        periods, bhadra = ap._unfavourable(date(2026, 11, 25))
        names = [r["name"] for r in periods]
        self.assertIn("Kharmas", names)
        self.assertIn("Panchak", names)
        self.assertTrue(bhadra)

    def test_city_search_is_computed_live_and_canonical_to_the_main_page(self):
        res = self.client.get("/aaj-ka-panchang/?city=Mumbai")
        self.assertEqual(res.status_code, 200)
        self.assertNotIn("Last-Modified", res)
        self.assertContains(res, 'rel="canonical" href="http')
        self.assertContains(res, '/aaj-ka-panchang/"')


class PanchangTimeRuleTests(TestCase):
    """Textbook rules for the day's periods, checked for every weekday (audit of 2026-11-24)."""
    RAHU = [8, 2, 7, 5, 6, 4, 3]          # which eighth of daytime, Sunday first
    YAMA = [5, 4, 3, 2, 1, 7, 6]
    GULIKA = [7, 6, 5, 4, 3, 2, 1]
    DAY_FIRST = ["Udveg", "Amrit", "Rog", "Labh", "Shubh", "Char", "Kaal"]
    DAY_SEQ = ["Udveg", "Char", "Labh", "Amrit", "Kaal", "Shubh", "Rog"]
    HORA_SEQ = ["Sun", "Venus", "Mercury", "Moon", "Saturn", "Jupiter", "Mars"]
    LORD = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn"]

    def _day(self, d):
        import pytz
        from datetime import datetime, timedelta as td
        from core.utils.astro_calculations import get_panchang
        tz = pytz.timezone("Asia/Kolkata")
        p = get_panchang(target_date=tz.localize(datetime.combine(d, datetime.min.time()) + td(hours=12)),
                         lat=28.6139, lon=77.2090, timezone_str="Asia/Kolkata", city_name="Delhi")
        minutes = lambda hm: int(hm[:2]) * 60 + int(hm[3:5])
        return p, minutes

    def test_rahu_yama_gulika_choghadiya_and_hora_every_weekday(self):
        from datetime import timedelta as td
        for i in range(7):
            d = date(2026, 11, 22) + td(days=i)
            v = (d.weekday() + 1) % 7
            p, m = self._day(d)
            sr, ss = m(p["sunrise"]), m(p["sunset"])
            part = (ss - sr) / 8
            for key, table in (("rahukaalstart", self.RAHU), ("yamakaalstart", self.YAMA), ("gulikakaalstart", self.GULIKA)):
                self.assertAlmostEqual(m(p[key]), sr + part * (table[v] - 1), delta=2, msg=(d, key))
            ch = p["choghadiya"]
            names = [x["name"] for x in sorted(ch["day_ausp"] + ch["day_inausp"], key=lambda x: x["start"])]
            k = self.DAY_SEQ.index(self.DAY_FIRST[v])
            self.assertEqual(names, [self.DAY_SEQ[(k + j) % 7] for j in range(8)], d)
            k = self.HORA_SEQ.index(self.LORD[v])
            self.assertEqual([h["planet"] for h in p["day_horas"] + p["night_horas"]],
                             [self.HORA_SEQ[(k + j) % 7] for j in range(24)], d)

    def test_moonrise_and_moonset_use_the_local_day(self):
        # astral gave "No moonset" on 23 Nov 2026 although the Moon set at about 05:11 in Delhi
        import pytz
        from datetime import datetime
        from core.utils.astro_calculations import get_panchang
        p, _ = self._day(date(2026, 11, 23))
        self.assertEqual(p["moonset"][:4], "05:1")
        tz = pytz.timezone("Asia/Kolkata")
        early = get_panchang(target_date=tz.localize(datetime(2026, 11, 23, 1, 0)), lat=28.6139, lon=77.2090,
                             timezone_str="Asia/Kolkata", city_name="Delhi")      # 01:00 IST is still 22 Nov in UTC
        self.assertEqual(early["moonset"], p["moonset"])
        self.assertEqual(early["moonrise"], p["moonrise"])


class KumbhMelaTests(TestCase):
    """/kumbh-mela/: announced snan dates, Guru's sign windows, and the links into festival pages and the calendar."""

    def test_guru_windows_match_known_kumbh(self):
        from core.utils import kumbh
        w = kumbh.guru_windows(date(2020, 1, 1), years=20)
        # Nashik Simhastha: flags up 31 Oct 2026, down 24 Jul 2028 - exactly Guru's stay in Simha
        self.assertIn((date(2026, 10, 31), date(2028, 7, 24)), w[4])
        self.assertTrue(any(a <= date(2021, 4, 12) <= b for a, b in w[10]))     # Haridwar Kumbh 2021
        self.assertTrue(any(a <= date(2025, 1, 29) <= b for a, b in w[1]))      # Prayagraj Maha Kumbh 2025
        self.assertTrue(any(a <= date(2037, 1, 20) <= b for a, b in w[1]))      # Prayagraj 2037
        self.assertTrue(any(a <= date(2033, 4, 14) <= b for a, b in w[10]))     # Haridwar 2033

    def test_snans_agree_with_our_festival_dates(self):
        from core.utils import kumbh
        for m in kumbh.MELAS:
            for s in m["snans"]:
                if s["slug"]:
                    rows = fc.get_festival_by_slug(s["slug"], s["date"].year)
                    self.assertTrue(any(abs((f["date"] - s["date"]).days) <= 1 for f in rows), (m["key"], s["name"]))

    def test_page_in_both_languages(self):
        r = self.client.get("/kumbh-mela/")
        self.assertContains(r, "Haridwar Ardh Kumbh 2027")
        self.assertContains(r, '"@type":"Event"')
        self.assertContains(r, "/festivals/2027/mauni-amavasya/")
        r = self.client.get("/hi/kumbh-mela/")
        self.assertContains(r, "हरिद्वार अर्ध कुम्भ 2027")
        self.assertContains(r, "अगला कुम्भ मेला कब है?")

    def test_festival_page_and_calendar_link_to_kumbh(self):
        r = self.client.get("/festivals/2027/makar-sankranti/")
        self.assertContains(r, "This day is also a snan of the")
        self.assertContains(r, "14 or 15 January?")
        self.assertContains(self.client.get("/hi/festivals/2027/mauni-amavasya/"), "मौन क्यों?")
        cal = self.client.get("/festivals/2027/").content.decode()
        self.assertIn('href="/kumbh-mela/#haridwar-2027"', cal)
        cal = self.client.get("/festivals/2026/").content.decode()
        self.assertNotIn("/festivals/2026/kedarnath-dham-kapat/", cal)   # shrine windows have no festival page


class CityChoghadiyaHoraVratTests(TestCase):
    """City panchang pages, choghadiya / hora pages and the vrat date lists."""

    def test_choghadiya_and_hora_sequences(self):
        from core.utils import cities, day_periods as dp
        p = dp.periods(cities.get("varanasi"), date(2026, 11, 25))          # a Wednesday
        self.assertEqual([x["name"] for x in p["choghadiya"]["day"]],
                         ["Labh", "Amrit", "Kaal", "Shubh", "Rog", "Udveg", "Char", "Labh"])
        self.assertEqual([x["name"] for x in p["choghadiya"]["night"]][0], "Udveg")
        self.assertEqual(p["hora"]["day"][0]["planet"], "Mercury")           # first hora = lord of the day
        self.assertEqual(p["hora"]["night"][0]["planet"], "Sun")
        self.assertEqual(p["choghadiya"]["night"][-1]["end"], p["next_sunrise"])
        self.assertEqual(len(p["hora"]["day"]) + len(p["hora"]["night"]), 24)

    def test_city_pages(self):
        r = self.client.get("/aaj-ka-panchang/mumbai/")
        self.assertContains(r, "Aaj Ka Panchang Mumbai")
        self.assertContains(r, "/aaj-ka-choghadiya/mumbai/")
        r = self.client.get("/hi/aaj-ka-panchang/mumbai/")
        self.assertContains(r, "आज का पंचांग मुंबई")
        self.assertEqual(self.client.get("/aaj-ka-panchang/delhi/").status_code, 200)       # its own page since Dec 2026
        self.assertRedirects(self.client.get("/aaj-ka-panchang/varanasi/"), "/aaj-ka-panchang/", status_code=301)
        self.assertEqual(self.client.get("/aaj-ka-panchang/atlantis/").status_code, 404)

    def test_choghadiya_and_hora_pages(self):
        self.assertContains(self.client.get("/aaj-ka-choghadiya/"), "Aaj Ka Choghadiya Varanasi")
        self.assertContains(self.client.get("/hi/aaj-ka-choghadiya/pune/"), "आज का चौघड़िया पुणे")
        self.assertContains(self.client.get("/aaj-ki-hora/kolkata/"), "Aaj Ki Hora Kolkata")
        self.assertRedirects(self.client.get("/aaj-ki-hora/varanasi/"), "/aaj-ki-hora/", status_code=301)

    def test_vrat_lists_agree_with_festival_engine(self):
        from core.utils import vrat
        rows = vrat.rows("ekadashi", 2026)
        self.assertEqual(len(rows), len(fc.get_festivals_for_year(2026, ["Ekadashi"])))
        self.assertTrue(any(r["name"] == "Padmini Ekadashi" for r in rows))     # Adhik Jyeshtha 2026
        self.assertTrue(all(r["parana_from"] for r in rows))
        self.assertTrue(all(r["moonrise"] for r in vrat.rows("sankashti-chaturthi", 2026)))
        r = self.client.get("/vrat/ekadashi/2026/")
        self.assertContains(r, "Utpanna Ekadashi")
        self.assertContains(self.client.get("/hi/vrat/pradosh/2026/"), "प्रदोष व्रत 2026")
        self.assertContains(self.client.get("/vrat/"), "Sankashti Chaturthi")
        self.assertEqual(self.client.get("/vrat/nope/2026/").status_code, 404)


class RashifalTests(TestCase):
    """Daily rashifal: all nine grahas' gochar with vedha, dignity, drishti and the Moon's company; never random."""

    def test_reading_follows_the_sky(self):
        from core.utils import rashifal as rf
        x = rf.compute(date(2026, 11, 25))                  # Moon in Vrishabh (Rohini); Shani in Meen; Sun in Vrishchik
        self.assertEqual(x["moon_sign"], 1)
        self.assertEqual(x["nakshatra"], "Rohini")
        by = {r["slug"]: r for r in x["readings"]}
        self.assertEqual(by["vrishabh"]["moon_house"], 1)
        self.assertEqual(by["mithun"]["moon_house"], 12)
        for slug in ("kumbh", "meen", "mesh"):              # Sade Sati
            self.assertTrue(any("Sade Sati" in line[0] for line in by[slug]["longer"]), slug)
        for slug in ("simha", "dhanu"):                     # Dhaiya
            self.assertTrue(any("Dhaiya" in line[0] for line in by[slug]["longer"]), slug)
        # Simha: Moon in the 10th is blocked by the Sun in the 4th (vedha)
        self.assertIn("vedha", by["simha"]["moon_line"][0])
        self.assertTrue(all(2 <= r["rating"] <= 5 for r in x["readings"]))
        self.assertTrue(all(r["hora"] for r in x["readings"]))
        self.assertEqual(rf.compute(date(2026, 11, 25))["readings"][4]["headline"], by["simha"]["headline"])   # deterministic

    def test_vedha_and_dignity(self):
        from core.utils import rashifal as rf
        sky = {p: {"lon": 0, "sign": 0, "speed": 1, "vakri": False} for p in rf.PLANETS}
        sky["Sun"].update(lon=95, sign=3)
        sky["Moon"].update(lon=280, sign=9)                 # 10th from Mesh: good
        sky["Mars"].update(lon=100, sign=3)                 # 4th from Mesh: the Moon's vedha house
        sc = rf.score(0, sky)
        self.assertEqual(sc["parts"]["Moon"]["vedha"], "Sun")   # Sun reaches the 4th first in PLANETS order
        self.assertEqual(sc["parts"]["Moon"]["base"], 0.0)
        self.assertEqual(rf._dignity("Jupiter", 3), ("exalted", 1.25))
        self.assertEqual(rf._dignity("Saturn", 0)[0], "debilitated")

    def test_polish_checks(self):
        from core.utils import rashifal_llm as llm
        src = {"en": {"headline": "A good day.", "career": "Work goes well."},
               "hi": {"headline": "अच्छा दिन।", "career": "काम अच्छा चलेगा।"}}
        ok = {"en": {"headline": "A good, steady day.", "career": "Work is likely to go well."},
              "hi": {"headline": "अच्छा और स्थिर दिन।", "career": "काम अच्छा चलने की सम्भावना है।"}}
        self.assertTrue(llm.polish_ok(src, ok))
        bad_digit = {**ok, "en": {**ok["en"], "career": "Work goes well after 3 pm."}}
        self.assertFalse(llm.polish_ok(src, bad_digit))
        scary = {**ok, "en": {**ok["en"], "headline": "Beware of an accident today."}}
        self.assertFalse(llm.polish_ok(src, scary))
        english_in_hindi = {**ok, "hi": {**ok["hi"], "career": "Career अच्छा रहेगा।"}}
        self.assertFalse(llm.polish_ok(src, english_in_hindi))
        self.assertFalse(llm.polish_ok(src, {"en": ok["en"]}))

    def test_pages(self):
        r = self.client.get("/rashifal/")
        self.assertContains(r, "Aaj Ka Rashifal")
        self.assertContains(r, "/rashifal/kumbh/")
        r = self.client.get("/hi/rashifal/mesh/")
        self.assertContains(r, "आज का मेष राशिफल")
        self.assertContains(r, "https://wa.me/?text=")
        self.assertContains(r, "ताराबल")
        self.assertEqual(self.client.get("/rashifal/aries/").status_code, 404)


class AppAndPushTests(TestCase):
    """Install-as-app (manifest, service worker) and the morning notification (core/utils/webpush.py)."""
    FCM = "https://fcm.googleapis.com/fcm/send/abc123"
    KEYS = {"VAPID_PUBLIC_KEY": "BPUBLICKEY", "VAPID_PRIVATE_KEY": "PRIVATEKEY", "VAPID_SUBJECT": "https://example.com"}

    def _sub(self, endpoint=None, **extra):
        import json
        body = {"subscription": {"endpoint": endpoint or self.FCM, "keys": {"p256dh": "p" * 87, "auth": "a" * 22}}}
        body.update(extra)
        return self.client.post("/push/subscribe/", json.dumps(body), content_type="application/json")

    def test_manifest_and_worker(self):
        import json
        m = json.loads(self.client.get("/manifest.webmanifest").content)
        self.assertEqual(m["start_url"], "/aaj-ka-panchang/?source=app")
        self.assertEqual(m["display"], "standalone")
        self.assertTrue({"192x192", "512x512"} <= {i["sizes"] for i in m["icons"]})
        self.assertTrue(any(i["purpose"] == "maskable" for i in m["icons"]))
        self.assertEqual(json.loads(self.client.get("/manifest-hi.webmanifest").content)["lang"], "hi")
        sw = self.client.get("/sw.js")
        self.assertEqual(sw["Content-Type"], "application/javascript")
        self.assertEqual(sw["Service-Worker-Allowed"], "/")
        self.assertIn("showNotification", sw.content.decode())
        self.assertEqual(self.client.get("/offline/").status_code, 200)
        page = self.client.get("/aaj-ka-panchang/").content.decode()
        self.assertIn('rel="manifest"', page)
        self.assertIn("data-pwa-promo", page)

    def test_subscribe_needs_keys_and_a_real_push_service(self):
        from django.test import override_settings
        from core.models import PushSubscription
        self.assertEqual(self._sub().status_code, 400)                     # keys not set: feature off
        with override_settings(**self.KEYS):
            self.assertEqual(self._sub("https://evil.example.com/x").status_code, 400)
            self.assertEqual(self._sub("http://fcm.googleapis.com/x").status_code, 400)
            r = self._sub(lang="hi", city="mumbai")
            self.assertEqual(r.status_code, 200)
            s = PushSubscription.objects.get()
            self.assertEqual((s.lang, s.city), ("hi", "mumbai"))
            self._sub(lang="en", city="nowhere")                               # same browser: updated, unknown city -> default
            s = PushSubscription.objects.get()
            self.assertEqual((s.lang, s.city), ("en", "varanasi"))
            self.client.post("/push/unsubscribe/", '{"endpoint": "%s"}' % self.FCM, content_type="application/json")
            self.assertFalse(PushSubscription.objects.exists())

    def test_morning_send(self):
        from unittest import mock
        from django.test import override_settings
        from pywebpush import WebPushException
        from core.models import PushSubscription
        from core.utils import webpush
        msg = webpush.morning_message("hi", "varanasi")
        self.assertIn("नक्षत्र", msg["body"])
        self.assertIn("राहु काल", msg["body"])
        self.assertNotIn("Paksha", msg["body"])
        self.assertEqual(msg["url"], "/hi/aaj-ka-panchang/")
        self.assertEqual(webpush.morning_message("en", "pune")["url"], "/aaj-ka-panchang/pune/")
        ok = PushSubscription.objects.create(endpoint=self.FCM, p256dh="p", auth="a")
        gone = PushSubscription.objects.create(endpoint=self.FCM + "x", p256dh="p", auth="a", city="delhi")

        def fake(subscription_info, **kw):
            if subscription_info["endpoint"].endswith("x"):
                raise WebPushException("gone", response=mock.Mock(status_code=410))
        with override_settings(**self.KEYS), mock.patch("pywebpush.webpush", side_effect=fake):
            self.assertEqual(webpush.send_morning(), {"ok": 1, "gone": 1, "error": 0})
            self.assertFalse(PushSubscription.objects.filter(pk=gone.pk).exists())
            ok.refresh_from_db()
            self.assertIsNotNone(ok.last_sent_at)
            self.assertEqual(webpush.send_morning(), {"ok": 0, "gone": 0, "error": 0})    # re-run: not sent twice


class HinduCalendarTests(TestCase):
    """Monthly calendar grid (/hindu-calendar/) and its free PDF; dates agree with the festival engine."""

    def test_november_2026(self):
        from core.utils import hindu_calendar as hc
        m = hc.compute(2026, 11)
        self.assertEqual(len(m["days"]), 30)
        self.assertEqual(m["weeks"][0][0]["day"], 1)                         # 1 Nov 2026 is a Sunday
        by = {x["day"]: x for x in m["days"]}
        self.assertEqual([d for d, x in by.items() if x["ekadashi"]], [5, 21])
        self.assertEqual([d for d, x in by.items() if x["amavasya"]], [9])
        self.assertEqual([d for d, x in by.items() if x["purnima"]], [24])
        self.assertIn("Rama Ekadashi", [f["name"] for f in by[5]["festivals"]])
        self.assertEqual((by[25]["paksha"], by[25]["tithi"], by[25]["nakshatra"]), ("Krishna", "Pratipada", "Rohini"))
        self.assertEqual(by[21]["kshaya"], "Dvadashi")

    def test_pages_and_pdf(self):
        r = self.client.get("/hindu-calendar/2026/november/")
        self.assertContains(r, "Hindu Calendar November 2026")
        self.assertContains(r, "/hindu-calendar/2026/november/pdf/")
        self.assertContains(self.client.get("/hi/hindu-calendar/2026/november/"), "हिन्दू कैलेंडर नवंबर 2026")
        self.assertEqual(self.client.get("/hindu-calendar/").status_code, 200)
        self.assertEqual(self.client.get("/hindu-calendar/2026/smarch/").status_code, 404)
        self.assertEqual(self.client.get("/hindu-calendar/1800/may/").status_code, 404)
        pdf = self.client.get("/hi/hindu-calendar/2026/november/pdf/")
        self.assertEqual(pdf["Content-Type"], "application/pdf")
        self.assertTrue(pdf.content.startswith(b"%PDF"))

    def test_pdf_has_notes_fields(self):
        """Every date, every month and the dates-to-remember page can be typed in (fillable PDF)."""
        import io
        import re
        from pypdf import PdfReader
        month = PdfReader(io.BytesIO(self.client.get("/hindu-calendar/2027/march/pdf/").content))
        self.assertEqual(len(month.pages), 2)                           # grid, then the details page
        fields = month.get_fields()
        self.assertEqual(len([f for f in fields if re.fullmatch(r"2027-03-\d\d", f)]), 31)
        self.assertIn("2027-03-22", fields)
        self.assertIn("2027-03-notes", fields)
        from unittest import mock
        from core.utils import calendar_files as cf
        with mock.patch.object(cf, "_drive", return_value={}):       # made here, not the Drive redirect
            year = self.client.get("/hi/hindu-calendar/2027/pdf/")
        self.assertEqual(year["Content-Type"], "application/pdf")
        r = PdfReader(io.BytesIO(year.content))
        self.assertEqual(len(r.pages), 26)                              # cover, 12 x (grid + details), dates
        names = r.get_fields()
        self.assertEqual(len([f for f in names if re.fullmatch(r"2027-\d\d-\d\d", f)]), 365)
        self.assertEqual(len([f for f in names if f.endswith("-dates")]), 12)
        self.assertTrue(all(f"2027-{m:02d}-notes" in names for m in range(1, 13)))
        self.assertEqual(self.client.get("/hindu-calendar/1990/pdf/").status_code, 404)
        page = self.client.get("/hi/hindu-calendar/2027/march/")
        self.assertContains(page, 'action="/hi/hindu-calendar/2027/pdf/"')
        self.assertContains(page, 'value="mumbai"')

    def test_pdf_is_for_the_chosen_city(self):
        """Sunrise, sunset and the file name follow ?city=; an unknown town is a 404, not Varanasi's calendar."""
        from pypdf import PdfReader
        import io
        r = self.client.get("/hindu-calendar/2027/january/pdf/?city=mumbai&lang=en&months=amanta")
        self.assertIn("hindu-calendar-2027-january-mumbai-amanta.pdf", r["Content-Disposition"])
        text = PdfReader(io.BytesIO(r.content)).pages[0].extract_text()
        self.assertIn("Mumbai", text)
        self.assertIn("07:1", text)                                     # Mumbai sunrise in January is after 7:10
        self.assertEqual(self.client.get("/hindu-calendar/2027/pdf/?city=other&town=Zzqxville").status_code, 404)

    def test_ready_made_files_redirect_to_drive(self):
        from unittest import mock
        from core.utils import calendar_files as cf
        with mock.patch.object(cf, "_drive", return_value={"2027": {"pune:hi:amanta": "FILE123"}}):
            r = self.client.get("/hindu-calendar/2027/pdf/?city=pune&lang=hi&months=amanta")
        self.assertEqual(r.status_code, 302)
        self.assertEqual(r["Location"], "https://drive.usercontent.google.com/download?id=FILE123&export=download")

    def test_marked_tithis_are_made_here_not_drive(self):
        """Up to three tithis are highlighted; such a file is personal, so it never redirects to Drive."""
        from unittest import mock
        from core.utils import calendar_files as cf
        with mock.patch.object(cf, "_drive", return_value={"2027": {"pune:en:amanta": "FILE123"}}):
            r = self.client.get("/hindu-calendar/2027/august/pdf/?city=pune&lang=en&months=amanta"
                                "&mark=ekadashi&mark=sankashti&mark=purnima&mark=amavasya")
        self.assertEqual(r.status_code, 200)
        self.assertIn("ekadashi-sankashti-purnima.pdf", r["Content-Disposition"])     # the fourth is dropped
        import io
        from pypdf import PdfReader
        text = PdfReader(io.BytesIO(r.content)).pages[0].extract_text()
        self.assertIn("your tithis", text)
        self.assertIn("Nakshatra (N)", text)

    def test_calendar_pdf_page_and_city_cards(self):
        """/hindu-calendar-pdf/ lists every site city's files (site links, no Drive ids); city pages link theirs."""
        from core.utils import cities
        r = self.client.get("/hi/hindu-calendar-pdf/")
        self.assertContains(r, "हिन्दू कैलेंडर")
        self.assertContains(r, "PDF Download")
        self.assertNotContains(r, "drive.google")
        self.assertNotContains(r, "usercontent")
        for c in cities.CITIES:
            self.assertContains(r, f"?city={c['key']}&amp;lang=hi")
        self.assertContains(r, '"@type":"FAQPage"')
        page = self.client.get("/aaj-ka-panchang/mumbai/")
        self.assertContains(page, "Mumbai Hindu Calendar")
        self.assertContains(page, "?city=mumbai&amp;lang=en&amp;months=amanta")

    def test_every_site_city_has_ready_files(self):
        from core.utils import calendar_files as cf
        from core.utils import cities
        for c in cities.CITIES:
            for hindi in (True, False):
                for system in cf.SYSTEMS:
                    self.assertTrue(cf.drive_url(2027, c["key"], hindi, system), (c["key"], hindi, system))

    def test_calendar_extras(self):
        """Regional festivals, melas, holidays and national days for the calendar; no Halloween."""
        from datetime import date
        from core.utils import calendar_extras as ce
        rows = {(r["date"], r["name"][0]) for r in ce.regional(2027)}
        self.assertIn((date(2027, 1, 15), "Thai Pongal"), rows)
        self.assertIn((date(2027, 4, 14), "Baisakhi"), rows)
        self.assertIn((date(2027, 10, 28), "Kali Puja"), rows)          # nishita Amavasya, the night before Diwali
        self.assertIn((date(2027, 9, 29), "Mahalaya / Bathukamma begins"), rows)
        self.assertIn((date(2027, 8, 2), "Nashik-Trimbakeshwar Kumbh: First Amrit Snan (Amavasya)"), rows)
        self.assertEqual(len(ce.holidays(2027)), 17)
        names = [r["name"][0] for r in ce.days(2027)]
        self.assertIn("International Yoga Day", names)
        self.assertNotIn("Halloween", " ".join(names))


class SearchConsoleFixTests(TestCase):
    """Search Console reports of 2026-11-27: www duplicate host, retired shrine URLs, path-like JS strings."""

    def test_www_redirects_to_bare_domain_in_one_hop(self):
        from django.test import override_settings
        from core.middleware import CanonicalHostMiddleware
        with override_settings(SITE_URL="https://varanasipanchang.com", ALLOWED_HOSTS=["*"]):
            from django.http import HttpResponse
            mw = CanonicalHostMiddleware(lambda r: HttpResponse("ok"))
            from django.test import RequestFactory
            r = mw(RequestFactory().get("/hi/festivals/?x=1", HTTP_HOST="www.varanasipanchang.com"))
            self.assertEqual((r.status_code, r["Location"]), (301, "https://varanasipanchang.com/hi/festivals/?x=1"))
            r = mw(RequestFactory().get("/", HTTP_HOST="varanasipanchang.com"))
            self.assertEqual(r.status_code, 200)

    def test_retired_shrine_pages_redirect_to_calendar(self):
        r = self.client.get("/hi/festivals/2026/kedarnath-dham-kapat/")
        self.assertEqual((r.status_code, r["Location"]), (301, "/hi/festivals/2026/"))
        self.assertEqual(self.client.get("/festivals/2026/no-such-festival/").status_code, 404)

    def test_no_crawlable_fake_paths_in_inline_js(self):
        html = self.client.get("/").content.decode()
        self.assertNotIn("/prefix/", html)


class KundaliAuditFixTests(TestCase):
    """Fixes from the 28 Nov 2026 review of the Obama and Diana sample PDFs."""

    def test_wide_same_sign_joining_is_reduced_and_says_how_far(self):
        from core.pdf.kundali_report import _DoshaChart
        from core.utils.dosha_remedies import individual_doshas
        # Obama: Mars Leo 29°15', Rahu Leo 3°59' - same sign, 25° apart
        wide = individual_doshas(_DoshaChart({"Mars": 4, "Rahu": 4, "Ketu": 10},
                                             {"Mars": 149.26, "Rahu": 123.99, "Ketu": 303.99}, 9))["angarak"]
        self.assertEqual(wide["severity"], "low")
        self.assertIn("25°16′ apart (a wide joining", wide["reasons"][0])
        close = individual_doshas(_DoshaChart({"Mars": 4, "Rahu": 4, "Ketu": 10},
                                              {"Mars": 128.0, "Rahu": 123.99, "Ketu": 303.99}, 9))["angarak"]
        self.assertEqual(close["severity"], "medium")
        from core.utils import milan_hi
        from django.utils import translation
        with translation.override("hi"):
            hi = milan_hi.sentence(wide["reasons"][0])
        self.assertIn("दूर की युति", hi)
        self.assertNotIn("Mars", hi)

    def test_debilitated_jupiter_only_reduces_mangal_dosha(self):
        from core.utils.dosha_remedies import mangal_dosha
        # Capricorn Lagna with Jupiter in it (debilitated); Mars in Cancer, 7th from the Lagna
        m = mangal_dosha({"Mars": 3, "Jupiter": 9}, {}, 9, refs=("Lagna",))
        self.assertNotIn("jupiter_lagna", [k for k, _ in m["parihara"]])
        self.assertIn("jupiter_lagna_weak", [k for k, _ in m["reducers"]])
        from core.pdf.kundali_report import mangal_reasons_text
        self.assertTrue(any("आंशिक" in line for line in mangal_reasons_text(m, "hi")))

    def test_single_chart_text_does_not_claim_a_partner_check(self):
        from core.pdf.kundali_report import DOSHA_INFO
        self.assertIn("not part of this single-chart report", DOSHA_INFO["mangal"][1][0])


class KundaliAuditFixTests2(TestCase):
    """Second review (28 Nov 2026): historical charts, retrograde strength, varga safeguards."""

    def test_historical_levels(self):
        from core.pdf.kundali_report import historical_level
        now = datetime(2026, 11, 28)
        self.assertEqual(historical_level(datetime(1869, 10, 2), now), "certain")
        self.assertEqual(historical_level(datetime(1900, 1, 1), now), "likely")
        self.assertIsNone(historical_level(datetime(1961, 8, 4), now))

    def test_retrograde_adds_cheshta_bala_without_changing_the_label(self):
        from core.utils.kundali_yogas import Chart, planet_strength
        signs = {"Sun": 4, "Moon": 1, "Mars": 4, "Mercury": 3, "Jupiter": 9, "Venus": 2, "Saturn": 9,
                 "Rahu": 4, "Ketu": 10}
        lons = {k: v * 30 + 15 for k, v in signs.items()}
        lons["Sun"] = 130.0
        plain = planet_strength(Chart(signs, lons, 9), "Saturn")
        retro = planet_strength(Chart(signs, lons, 9, retro={"Saturn"}), "Saturn")
        self.assertEqual(plain[0], retro[0])
        self.assertIn("Cheshta Bala", retro[1][0])
        self.assertIn("more intense", retro[1][0])
        self.assertIn("वक्री", retro[1][1])

    def test_varga_safeguards(self):
        from core.utils import varga
        with self.assertRaises(ValueError):
            varga.varga_sign(100.0, 8)
        # nakshatra in every varga is the natal one (100° = Pushya)
        self.assertEqual(varga.position(100.0, 9)["nakshatra"], varga.position(100.0, 1)["nakshatra"])
        # D30 boundaries: odd sign (Aries) and even sign (Taurus)
        for deg, sign in ((4.999, 0), (5.0, 10), (10.0, 8), (18.0, 2), (25.0, 6), (29.999, 6)):
            self.assertEqual(varga.varga_sign(deg, 30), sign, deg)
        for deg, sign in ((4.999, 1), (5.0, 5), (12.0, 11), (20.0, 9), (25.0, 7)):
            self.assertEqual(varga.varga_sign(30 + deg, 30), sign, deg)

        class NoLagna:
            planetary_positions = {"Sun": {"longitude_sidereal": 10.0}}
            ascendant = {}
        self.assertEqual(varga.charts_for_kundali(NoLagna()), ({}, {}))


class HistoricalTimeD24AndNeechaBhangaTests(TestCase):
    """Owner's decisions of 28 Nov 2026: local mean time before standard time, D24 as in the textbooks,
    Neechabhanga Raja Yoga by Phaladeepika ch. 7."""

    def test_birth_before_standard_time_uses_the_birthplaces_local_mean_time(self):
        from core.utils.geo import localize_birth
        gandhi = localize_birth(datetime(1869, 10, 2, 7, 12), "Asia/Kolkata", 69.6293)
        self.assertEqual(gandhi.tzname(), "LMT")
        self.assertEqual(int(gandhi.utcoffset().total_seconds()), round(69.6293 / 15 * 3600))   # +4:38:31
        einstein = localize_birth(datetime(1879, 3, 14, 11, 30), "Europe/Berlin", 9.9876)
        self.assertEqual(einstein.tzname(), "LMT")
        modi = localize_birth(datetime(1950, 9, 17, 11, 0), "Asia/Kolkata", 72.6386)
        self.assertEqual(modi.utcoffset().total_seconds(), 5.5 * 3600)
        from core.kundali_calculator import KundaliCalculator
        asc = KundaliCalculator(gandhi, 21.6417, 69.6293, gandhi.utcoffset().total_seconds() / 3600)\
            .calculate_all_data()["ascendant"]
        self.assertEqual(asc["sign_sidereal"], "Libra")          # the published chart; Kolkata time gave Virgo

    def test_d24_counts_from_leo_for_odd_signs_and_cancer_for_even(self):
        from core.utils.varga import varga_sign
        self.assertEqual(varga_sign(0.1, 24), 4)        # Aries, 1st part -> Leo
        self.assertEqual(varga_sign(30.1, 24), 3)       # Taurus, 1st part -> Cancer
        self.assertEqual(varga_sign(1.3, 24), 5)        # Aries, 2nd part -> Virgo

    def test_neecha_bhanga_names_the_phaladeepika_verse(self):
        from core.utils import kundali_yogas as ky
        # Capricorn Lagna: Jupiter debilitated in it, Saturn (its sign lord) there too
        signs = {"Sun": 4, "Moon": 1, "Mars": 4, "Mercury": 3, "Jupiter": 9, "Venus": 2, "Saturn": 9,
                 "Rahu": 4, "Ketu": 10}
        lons = {k: v * 30 + 15 for k, v in signs.items()}
        nb = [y for y in ky.find_yogas(signs, lons, 9) if y["key"] == "neecha_bhanga"]
        text = " ".join(r[0] for r in nb[0]["reasons"]) if nb and nb[0].get("reasons") else str(nb)
        self.assertIn("Phaladeepika 7.26", text)
        self.assertIn("Phaladeepika 7.30", text)

    def test_fifth_house_is_also_read_in_d24(self):
        from core.utils import kundali_houses as kh
        signs = {"Sun": 4, "Moon": 1, "Mars": 4, "Mercury": 3, "Jupiter": 9, "Venus": 2, "Saturn": 9,
                 "Rahu": 4, "Ketu": 10}
        lons = {k: v * 30 + 15 for k, v in signs.items()}
        fifth = kh.houses(signs, lons, 9, asc_lon=280.0)[4]
        self.assertIn("Siddhamsha (D24)", fifth["varga"][0])
        self.assertIn("सिद्धांश (D24)", fifth["varga"][1])


class LifeQuestionsTests(TestCase):
    """Customer questions (owner, 28 Nov 2026): plain answers, probable timing, reasons and basis, in both
    languages; the page shows the short form, the PDF the full one."""

    def _make(self):
        res = self.client.post("/kundali/generate", {"name": "Sample", "birth_date": "2000-05-15", "birth_time": "10:30",
                                                     "lat": "25.3176", "lon": "82.9739", "timezone": "Asia/Kolkata",
                                                     "kundali_type": "bride"})
        self.assertEqual(res.status_code, 302)
        return res["Location"]

    def test_every_topic_answers_in_both_languages_with_a_basis(self):
        from core.models import Kundali
        from core.view_kundali import chart_yogas_doshas, get_structured_dashas, _running_periods
        self._make()
        k = Kundali.objects.get()
        topics = chart_yogas_doshas(k, _running_periods(get_structured_dashas(k)))["answers"]
        keys = [t["key"] for t in topics]
        for key in ("marriage", "career", "business", "wealth", "rivals", "property", "children", "education",
                    "foreign", "health", "yogas", "dashas"):
            self.assertIn(key, keys)
        for t in topics:
            self.assertTrue(t["summary"][0] and t["summary"][1], t["key"])
            for q in t["qa"]:
                self.assertTrue(q["a"][1], (t["key"], q["q"][0]))
                self.assertNotRegex(q["a"][1], r"[A-Za-z]{5,} [a-z]{4,}", (t["key"], q["q"][0]))   # no English left
            if t["key"] not in ("dashas", "yogas"):
                self.assertTrue(t["reference"], t["key"])
        marriage = topics[keys.index("marriage")]
        self.assertTrue(marriage["timing"])                 # a young chart gets a probable period
        self.assertNotIn("divorce", " ".join(q["a"][0] for q in marriage["qa"]).lower())
        health = topics[keys.index("health")]
        self.assertIn("not a medical reading", health["caveats"][0][0])

    def test_page_shows_short_answers_and_pdf_has_the_chapters(self):
        url = self._make()
        r = self.client.get(url)
        self.assertContains(r, "Your questions answered")
        self.assertNotContains(r, "Technical details")       # buyers' and staff's page only (decisions 74)
        r = self.client.get("/hi" + url)
        self.assertContains(r, "आपके प्रश्नों के उत्तर")
        from core.models import Kundali
        from core.pdf import kundali_report
        k = Kundali.objects.get()
        import pytz
        data = kundali_report.collect(k, pytz.utc.localize(datetime(2026, 11, 28)))
        life = kundali_report.life_answers(k, data, pytz.utc.localize(datetime(2026, 11, 28)))
        self.assertEqual(len(life["personality"]), 12)

    def test_historical_chart_has_no_timing(self):
        from core.utils import life_questions
        signs = {"Sun": 4, "Moon": 1, "Mars": 4, "Mercury": 3, "Jupiter": 9, "Venus": 2, "Saturn": 9,
                 "Rahu": 4, "Ketu": 10}
        lons = {k: v * 30 + 15 for k, v in signs.items()}
        out = life_questions.build(signs=signs, lons=lons, asc=9, birth=datetime(1869, 10, 2),
                                   now=datetime(2026, 11, 28), historical="certain")
        self.assertFalse(any(t["timing"] for t in out["topics"]))
        self.assertNotIn("dashas", [t["key"] for t in out["topics"]])


class GoldenChartTests(TestCase):
    """Phase 1 of docs/engine-upgrade-plan.md: the calculation layer is locked. Positions must stay within one
    arc-second; Lagna, nakshatra, Mahadasha starts and D9/D10 signs must not change. Diana's values match the
    independent Swiss Ephemeris check in the upgrade brief (Lagna Scorpio 25°06'30", Sun Gemini 16°20'46" ...)."""

    GOLDEN = {
        "diana": {
            "birth": ('1961-07-01 19:45', 52.829, 0.515),
            "asc": 235.108376,
            "lons": {"Sun": 76.346019, "Moon": 301.720901, "Mars": 128.328675, "Mercury": 69.88436, "Jupiter": 281.780042, "Venus": 31.082804, "Saturn": 274.496966, "Rahu": 124.857868, "Ketu": 304.857868},
            "nak": {"Sun": 'Ardra', "Moon": 'Dhanishta', "Mars": 'Magha', "Mercury": 'Ardra', "Jupiter": 'Shravana', "Venus": 'Krittika', "Saturn": 'Uttara Ashadha', "Rahu": 'Magha', "Ketu": 'Dhanishta'},
            "md": [('Mars', '1961-07-01'), ('Rahu', '1964-02-05'), ('Jupiter', '1982-02-04'), ('Saturn', '1998-02-04')],
            "d9": {'Sun': 10, 'Moon': 6, 'Mars': 2, 'Mercury': 8, 'Jupiter': 0, 'Venus': 9, 'Saturn': 10, 'Rahu': 1, 'Ketu': 7}, "d9asc": 10,
            "d10": {'Sun': 7, 'Moon': 10, 'Mars': 6, 'Mercury': 5, 'Jupiter': 8, 'Venus': 9, 'Saturn': 6, 'Rahu': 5, 'Ketu': 11},
        },
        "obama": {
            "birth": ('1961-08-04 19:24', 21.3069, -157.8583),
            "asc": 294.733489,
            "lons": {"Sun": 109.229572, "Moon": 40.039086, "Mars": 149.258252, "Mercury": 99.013259, "Jupiter": 277.540275, "Venus": 68.471009, "Saturn": 272.012397, "Rahu": 123.986667, "Ketu": 303.986667},
            "nak": {"Sun": 'Ashlesha', "Moon": 'Rohini', "Mars": 'Uttara Phalguni', "Mercury": 'Pushya', "Jupiter": 'Uttara Ashadha', "Venus": 'Ardra', "Saturn": 'Uttara Ashadha', "Rahu": 'Magha', "Ketu": 'Dhanishta'},
            "md": [('Moon', '1961-08-04'), ('Mars', '1971-07-25'), ('Rahu', '1978-07-25'), ('Jupiter', '1996-07-24')],
            "d9": {'Sun': 8, 'Moon': 0, 'Mars': 8, 'Mercury': 5, 'Jupiter': 11, 'Venus': 8, 'Saturn': 9, 'Rahu': 1, 'Ketu': 7}, "d9asc": 4,
            "d10": {'Sun': 5, 'Moon': 0, 'Mars': 1, 'Mercury': 2, 'Jupiter': 7, 'Venus': 4, 'Saturn': 5, 'Rahu': 5, 'Ketu': 11},
        },
        "jobs": {
            "birth": ('1955-02-24 19:15', 37.7749, -122.4194),
            "asc": 149.055557,
            "lons": {"Sun": 312.512439, "Moon": 344.511634, "Mars": 5.854791, "Mercury": 291.126033, "Jupiter": 87.272262, "Venus": 267.936174, "Saturn": 207.926985, "Rahu": 250.174328, "Ketu": 70.174328},
            "nak": {"Sun": 'Shatabhisha', "Moon": 'Uttara Bhadrapada', "Mars": 'Ashwini', "Mercury": 'Shravana', "Jupiter": 'Punarvasu', "Venus": 'Uttara Ashadha', "Saturn": 'Vishakha', "Rahu": 'Mula', "Ketu": 'Ardra'},
            "md": [('Saturn', '1955-02-24'), ('Mercury', '1958-03-22'), ('Ketu', '1975-03-22'), ('Venus', '1982-03-22')],
            "d9": {'Sun': 9, 'Moon': 7, 'Mars': 1, 'Mercury': 3, 'Jupiter': 2, 'Venus': 8, 'Saturn': 2, 'Rahu': 3, 'Ketu': 9}, "d9asc": 8,
            "d10": {'Sun': 2, 'Moon': 11, 'Mars': 1, 'Mercury': 0, 'Jupiter': 11, 'Venus': 5, 'Saturn': 3, 'Rahu': 11, 'Ketu': 5},
        },
        "amitabh": {
            "birth": ('1942-10-11 16:00', 25.4358, 81.8463),
            "asc": 301.948288,
            "lons": {"Sun": 174.381284, "Moon": 190.317127, "Mars": 172.603455, "Mercury": 173.657181, "Jupiter": 90.537353, "Venus": 165.189504, "Saturn": 49.231329, "Rahu": 130.419698, "Ketu": 310.419698},
            "nak": {"Sun": 'Chitra', "Moon": 'Swati', "Mars": 'Hasta', "Mercury": 'Chitra', "Jupiter": 'Punarvasu', "Venus": 'Hasta', "Saturn": 'Rohini', "Rahu": 'Magha', "Ketu": 'Shatabhisha'},
            "md": [('Rahu', '1942-10-11'), ('Jupiter', '1955-11-07'), ('Saturn', '1971-11-07'), ('Mercury', '1990-11-06')],
            "d9": {'Sun': 4, 'Moon': 9, 'Mars': 3, 'Mercury': 4, 'Jupiter': 3, 'Venus': 1, 'Saturn': 2, 'Rahu': 3, 'Ketu': 9}, "d9asc": 6,
            "d10": {'Sun': 9, 'Moon': 9, 'Mars': 8, 'Mercury': 8, 'Jupiter': 11, 'Venus': 6, 'Saturn': 3, 'Rahu': 7, 'Ketu': 1},
        },
    }

    def _calc(self, when, lat, lon):
        from core.kundali_calculator import KundaliCalculator
        from core.utils.geo import localize_birth, timezone_for
        local = localize_birth(datetime.strptime(when, "%Y-%m-%d %H:%M"), timezone_for(lat, lon), lon)
        return KundaliCalculator(local, lat, lon, local.utcoffset().total_seconds() / 3600).calculate_all_data()

    def test_positions_lagna_nakshatra_dashas_and_vargas_are_unchanged(self):
        from core.utils import varga
        arcsec = 1 / 3600
        for key, g in self.GOLDEN.items():
            with self.subTest(native=key):
                d = self._calc(*g["birth"])
                self.assertAlmostEqual(d["ascendant"]["asc_sidereal"], g["asc"], delta=arcsec)
                for name, lon in g["lons"].items():
                    p = d["d1_chart"][name]
                    gap = abs((p["longitude_sidereal"] - lon + 180) % 360 - 180)
                    self.assertLessEqual(gap, arcsec, f"{key} {name}")
                    self.assertEqual(p["nakshatra"], g["nak"][name], f"{key} {name}")
                    self.assertEqual(varga.varga_sign(p["longitude_sidereal"], 9), g["d9"][name], f"{key} {name} D9")
                    self.assertEqual(varga.varga_sign(p["longitude_sidereal"], 10), g["d10"][name], f"{key} {name} D10")
                self.assertEqual(varga.varga_sign(d["ascendant"]["asc_sidereal"], 9), g["d9asc"])
                self.assertEqual([(b["mahadasha"]["planet"], b["mahadasha"]["start_date"][:10])
                                  for b in d["structured_dashas"][:4]], [tuple(x) for x in g["md"]])

    def test_diana_matches_the_independent_check_in_the_brief(self):
        d = self._calc(*self.GOLDEN["diana"]["birth"])
        def dms(x):
            x = x % 30
            s = round(x * 3600)
            return f"{s // 3600:02d}°{s % 3600 // 60:02d}'{s % 60:02d}\""
        self.assertEqual((d["ascendant"]["sign_sidereal"], dms(d["ascendant"]["asc_sidereal"])), ("Scorpio", "25°06'30\""))
        expected = {"Sun": "16°20'46\"", "Moon": "01°43'15\"", "Mars": "08°19'43\"", "Mercury": "09°53'04\"",
                    "Jupiter": "11°46'48\"", "Venus": "01°04'58\"", "Saturn": "04°29'49\"", "Rahu": "04°51'28\""}
        for name, want in expected.items():
            self.assertEqual(dms(d["d1_chart"][name]["longitude_sidereal"]), want, name)


class ReportMetricsTests(TestCase):
    """scripts/report_metrics.py: the measures used to judge each phase of the engine upgrade."""

    def test_sentence_repeat_and_word_counts(self):
        import importlib.util
        from pathlib import Path
        spec = importlib.util.spec_from_file_location(
            "report_metrics", Path(__file__).resolve().parent.parent / "scripts" / "report_metrics.py")
        rm = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(rm)
        charts = [{"answers": 2, "answer_texts": ["Owning property shows good support. Saturn sits in your tenth house.",
                                                  "Yes."], "words": [10, 1], "age_inappropriate": ["x"],
                   "contradictions": []},
                  {"answers": 1, "answer_texts": ["Owning property shows good support. Venus is strong in your chart."],
                   "words": [10], "age_inappropriate": [], "contradictions": ["y"]}]
        s = rm.summarise(charts)
        self.assertEqual((s["words_min"], s["words_max"]), (1, 10))
        self.assertEqual(s["repeated_sentence_pct"], 50.0)        # 2 of 4 sentences repeat across the charts
        self.assertEqual((s["age_inappropriate_windows"], s["contradictions"]), (1, 1))


class LifeStageGateTests(TestCase):
    """Phase 2 (docs/engine-upgrade-plan.md): the life-stage gate keeps the windows that matter at each age and drops
    the rest; the optional profile picks the question but never changes a calculation. The four natives are
    made up (not real people); on 28 Nov 2026 they are 17, 25, 33 and 45."""

    NATIVES = {
        "17": ("2009-04-14", "07:20", 25.3176, 82.9739, "groom",
               {"marital_status": "single", "has_children": "no", "occupation": "student"}),
        "25": ("2001-08-22", "13:05", 26.8467, 80.9462, "bride",
               {"marital_status": "single", "has_children": "no", "occupation": "private_job"}),
        "33": ("1993-02-03", "05:50", 26.9124, 75.7873, "groom",
               {"marital_status": "married", "has_children": "no", "occupation": "private_job"}),
        "45": ("1981-06-30", "21:40", 18.5204, 73.8567, "bride",
               {"marital_status": "divorced", "has_children": "", "occupation": "business"}),
    }
    SENSIBLE = {("marriage", "first_marriage"): (21, 45), ("marriage", "first_marriage_if"): (21, 45),
                ("children", "having"): (22, 42), ("children", "having_if"): (22, 42),
                ("education", "studies"): (0, 30), ("career", "first_job"): (18, 65), ("career", "job"): (18, 65)}

    def _topics(self, key, profile=None, birth=None):
        import pytz
        from core.models import Kundali
        from core.pdf import kundali_report
        d, t, lat, lon, kind, prof = birth or self.NATIVES[key]
        post = {"name": f"Native {key}", "birth_date": d, "birth_time": t, "lat": lat, "lon": lon,
                "timezone": "Asia/Kolkata", "kundali_type": kind, **(prof if profile is None else profile)}
        self.assertEqual(self.client.post("/kundali/generate", post).status_code, 302)
        k = Kundali.objects.order_by("-id").first()
        now = pytz.timezone("Asia/Kolkata").localize(datetime(2026, 11, 28, 12))
        return {t["key"]: t for t in kundali_report.life_answers(k, kundali_report.collect(k, now), now)["topics"]}, k

    def _no_relevant_window_dropped(self, t):
        lo, hi = self.SENSIBLE.get((t["key"], t["branch"]), (0, 85))
        kept = {(w["md"], w["end"]) for w in t["windows"]}
        for w in t["windows_raw"]:
            if w["age_start"] <= hi and w["age_end"] >= lo:
                self.assertIn((w["md"], w["end"]), kept, (t["key"], w))

    def test_relevant_windows_are_kept_at_17_25_33_and_45(self):
        t17, _ = self._topics("17")
        self.assertEqual(t17["education"]["branch"], "studies")
        self.assertTrue(t17["education"]["windows"])                        # studies at 17: kept
        self.assertTrue(all(w["age_start"] <= 30 for w in t17["education"]["windows"]))
        self.assertEqual(t17["career"]["branch"], "first_job")
        self.assertTrue(all(w["age_start"] >= 18 for w in t17["career"]["windows"]))
        t25, _ = self._topics("25")
        self.assertEqual(t25["marriage"]["branch"], "first_marriage")
        self.assertTrue(t25["marriage"]["windows"])                         # marriage at 25: kept
        self.assertTrue(all(21 <= w["age_start"] <= 45 for w in t25["marriage"]["windows"]))
        self.assertIn("about age", t25["marriage"]["qa"][0]["a"][0])
        t33, _ = self._topics("33")
        self.assertEqual((t33["children"]["branch"], t33["marriage"]["branch"]), ("having", "harmony"))
        self.assertTrue(t33["children"]["windows"])                         # children at 33: kept
        self.assertTrue(all(w["age_start"] <= 42 for w in t33["children"]["windows"]))
        t45, _ = self._topics("45")
        self.assertEqual(t45["marriage"]["branch"], "companionship")
        self.assertTrue(t45["marriage"]["windows"])                         # remarriage / companionship at 45: kept
        text = " ".join(q["a"][0] + " " + q["q"][0] for q in t45["marriage"]["qa"]).lower()
        for word in ("blame", "fault", "failed", "failure", "divorce"):
            self.assertNotIn(word, text)
        for topics in (t17, t25, t33, t45):
            for key in ("marriage", "children", "education", "career"):
                self._no_relevant_window_dropped(topics[key])

    def test_over_60_gets_no_first_marriage_children_or_studies_windows(self):
        topics, _ = self._topics("amitabh", birth=("1942-10-11", "16:00", 25.4358, 81.8463, "groom", {}))
        self.assertEqual(topics["marriage"]["branch"], "family_harmony")      # final review 5
        self.assertEqual(topics["career"]["branch"], "legacy")
        self.assertEqual(topics["education"]["branch"], "learning")
        self.assertEqual(topics["children"]["branch"], "grandchildren")
        self.assertEqual(topics["business"]["branch"], "manage")
        self.assertNotIn("rivals.exams", {q.get("qid") for q in topics["rivals"]["qa"]})
        self.assertNotIn("first period that supports marriage", topics["marriage"]["qa"][0]["a"][0])
        for t in topics.values():
            self.assertTrue(all(w["age_start"] <= 85 for w in t.get("windows", [])), t["key"])

    def test_blank_profile_keeps_the_wording_conditional(self):
        t25, _ = self._topics("25", profile={})
        self.assertEqual(t25["marriage"]["branch"], "first_marriage_if")
        self.assertIn("If you are not yet married", t25["marriage"]["qa"][0]["a"][0])
        t45, _ = self._topics("45", profile={"marital_status": "prefer_not"})
        self.assertEqual(t45["marriage"]["branch"], "harmony_if")
        self.assertIn("If you are married", t45["marriage"]["qa"][0]["a"][0])

    def test_profile_never_changes_a_calculation(self):
        from core.view_kundali import chart_yogas_doshas, get_structured_dashas, _running_periods
        _, with_profile = self._topics("33")
        _, without = self._topics("33", profile={})
        for field in ("planetary_positions", "ascendant", "divisional_charts", "dashas", "houses"):
            self.assertEqual(getattr(with_profile, field), getattr(without, field), field)
        houses = [chart_yogas_doshas(k, _running_periods(get_structured_dashas(k)))["houses"]
                  for k in (with_profile, without)]
        self.assertEqual([(h["house"], h["score"], h["verdict"]) for h in houses[0]],
                         [(h["house"], h["score"], h["verdict"]) for h in houses[1]])
        self.assertEqual(with_profile.profile(), {"marital_status": "married", "has_children": "no",
                                                  "occupation": "private_job"})
        self.assertEqual(without.profile(), {})

    def test_profile_fields_on_both_forms_with_validation(self):
        from core.models import Kundali
        r = self.client.get("/kundali/create")
        self.assertContains(r, "These answers choose which questions your reading answers and how it words them.")
        self.assertContains(r, 'value="prefer_not"')
        _, k = self._topics("25", profile={"marital_status": "prefer_not", "occupation": "astronaut"})
        self.assertEqual((k.marital_status, k.occupation), ("prefer_not", ""))     # unknown value ignored
        self.assertEqual(k.profile(), {})                                           # neither is relied on
        owner = User.objects.create_user("buyer", "buyer@example.com", "pw-12345!")
        Kundali.objects.filter(pk=k.pk).update(user=owner)
        self.client.force_login(owner)
        with override_settings(DEBUG=True):            # the test gateway is offered only in development
            r = self.client.get(f"/pay/kundali/{k.id}/")
            self.assertContains(r, "These answers choose which questions your reading answers and how it words them.")
            self.client.post(f"/pay/kundali/{k.id}/", {"name": "Buyer", "email": "buyer@example.com", "lang": "en",
                                                       "gateway": "dev", "marital_status": "married",
                                                       "has_children": "yes", "occupation": "government_job"})
        k.refresh_from_db()
        self.assertEqual(k.profile(), {"marital_status": "married", "has_children": "yes",
                                       "occupation": "government_job"})


class JudgementLayerTests(TestCase):
    """Phase 3 (docs/engine-upgrade-plan.md): one scored, reconciled verdict per topic, with confidence; the varga
    caps the headline; linked topics never show two flat, conflicting ratings, even with the age gate off."""

    FAMOUS = {"diana": ("1961-07-01 19:45", 52.8290, 0.5150, "bride"),
              "jobs": ("1955-02-24 19:15", 37.7749, -122.4194, "groom"),
              "obama": ("1961-08-04 19:24", 21.3069, -157.8583, "groom"),
              "amitabh": ("1942-10-11 16:00", 25.4358, 81.8463, "groom"),
              "t33": ("1993-02-03 05:50", 26.9124, 75.7873, "groom"),       # made-up test native
              "t45": ("1981-06-30 21:40", 18.5204, 73.8567, "bride")}       # made-up test native

    def _life(self, key, gate=True, profile=None):
        import pytz
        from core.kundali_calculator import KundaliCalculator
        from core.models import Kundali
        from core.pdf import kundali_report
        from core.utils.geo import localize_birth, timezone_for
        from core.view_kundali import save_dashas_to_database
        when, lat, lon, kind = self.FAMOUS[key]
        tz = timezone_for(lat, lon)
        local = localize_birth(datetime.strptime(when, "%Y-%m-%d %H:%M"), tz, lon)
        d = KundaliCalculator(local, lat, lon, local.utcoffset().total_seconds() / 3600).calculate_all_data()
        k = Kundali.objects.create(name=key, birth_date=local.replace(tzinfo=None), birth_place=key, birth_lat=lat,
                                   birth_lon=lon, birth_timezone=tz, kundali_type=kind,
                                   planetary_positions=d["d1_chart"], divisional_charts=d["divisional_charts"],
                                   houses=d["houses"], ascendant=d["ascendant"], dashas=d["structured_dashas"],
                                   **(profile or {}))
        save_dashas_to_database(k, d["structured_dashas"])
        now = pytz.timezone("Asia/Kolkata").localize(datetime(2026, 11, 28, 12))
        life = kundali_report.life_answers(k, kundali_report.collect(k, now), now, gate=gate)
        return {t["key"]: t for t in life["topics"]}, life

    def test_weights_are_provisional_and_every_factor_has_a_source(self):
        from core.interpret.judge import weights
        w = weights()
        self.assertEqual(w["status"], "provisional")
        for topic, factors in w["topics"].items():
            for key, f in factors.items():
                self.assertGreater(f["weight"], 0, (topic, key))
                self.assertTrue(f["source"].startswith(("classical", "tradition", "report convention")), (topic, key))

    def test_diana_marriage_headline_reflects_the_d9_weakness(self):
        topics, _ = self._life("diana")
        j = topics["marriage"]["judgement"]
        d9 = next(f for f in j["factors"] if f["key"] == "varga_d9")
        self.assertEqual(d9["value"], -1)
        self.assertNotIn(j["label"], ("strong", "good"))
        self.assertIn("the marriage chart (Navamsha, D9) shows it needs more effort", j["varga_note"][0])
        self.assertIn(j["varga_note"][0], topics["marriage"]["summary"][0])
        self.assertIn("नवमांश", j["varga_note"][1])

    def test_jobs_career_is_capped_by_d10_and_job_vs_business_is_one_verdict_with_the_gate_off(self):
        topics, life = self._life("jobs", gate=False)
        career, business = topics["career"], topics["business"]
        j = career["judgement"]
        self.assertEqual(next(f for f in j["factors"] if f["key"] == "varga_d10")["value"], -1)
        self.assertNotIn(j["label"], ("strong", "good"))
        self.assertIn("career chart (Dashamsha, D10)", j["varga_note"][0])
        job_answer = next(q for q in career["qa"] if q["q"][0].startswith("Job or independent"))["a"][0]
        biz_answer = next(q for q in business["qa"] if q["q"][0].startswith("Is business suitable"))["a"][0]
        self.assertIn(job_answer, biz_answer)                      # the same combined verdict in both places
        self.assertEqual(career["reconciliations"][0]["verdict"], business["reconciliations"][0]["verdict"])
        import importlib.util
        from pathlib import Path
        spec = importlib.util.spec_from_file_location(
            "report_metrics", Path(__file__).resolve().parent.parent / "scripts" / "report_metrics.py")
        rm = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(rm)
        m = rm.chart_metrics("jobs", life, datetime(1955, 2, 24, 19, 15), datetime(2026, 11, 28, 12))
        self.assertEqual(m["contradictions"], [])

    def test_confidence_is_lowered_near_a_sign_edge_and_shown(self):
        topics, _ = self._life("jobs")                             # Lagna at Leo 29.06 degrees
        j = topics["career"]["judgement"]
        self.assertIn("the Lagna sign changes with a 5-minute birth-time error", j["confidence_reasons"])
        self.assertIn(j["confidence"], ("medium", "low"))
        self.assertIn(f"Confidence: {j['confidence']}.", topics["career"]["summary"][0])
        self.assertIn("विश्वसनीयता", topics["career"]["summary"][1])
        diana, _ = self._life("diana")                             # Lagna at Scorpio 25.11 degrees
        self.assertNotIn("the Lagna sign changes with a 5-minute birth-time error",
                         diana["career"]["judgement"]["confidence_reasons"])

    def test_varga_flip_with_five_minutes_lowers_confidence(self):
        from core.interpret import judge
        topics, _ = self._life("jobs")
        flips = [k for k, t in topics.items() if t.get("judgement") and
                 "the varga check changes with a 5-minute birth-time error" in t["judgement"]["confidence_reasons"]]
        self.assertTrue(flips)                                     # Jobs's Lagna near the edge moves his vargas
        for key in flips:
            self.assertEqual(topics[key]["judgement"]["confidence"], "low" if len(
                topics[key]["judgement"]["confidence_reasons"]) >= 2 else "medium")
        self.assertTrue(judge.weights()["confidence"]["birth_time_minutes"] == 5)


class JudgementReviewFixTests(TestCase):
    """Fixes from the Phase 3 review (A1-A5, B1-B7, C1-C2, F1)."""

    FAMOUS = JudgementLayerTests.FAMOUS
    _life = JudgementLayerTests._life

    def test_a1_reconciliation_cites_only_factors_pointing_the_right_way(self):
        for key in ("diana", "jobs", "obama", "amitabh", "t33"):
            for gate in (True, False):
                topics, _ = self._life(key, gate=gate)
                for t in topics.values():
                    for rec in t.get("reconciliations", []):
                        for c in rec.get("cited", []):
                            if c["role"] == "strength":
                                self.assertGreater(c["contribution"], 0, (key, rec["pair"], c))
                            else:
                                self.assertLess(c["contribution"], 0, (key, rec["pair"], c))

    def test_a2_job_side_factors_are_exposed_and_the_6th_house_is_cited_only_when_positive(self):
        for key in ("diana", "obama", "jobs", "amitabh"):
            topics, _ = self._life(key, gate=False)
            job_side = topics["career"]["judgement_job_side"]
            d1_6th = next(f for f in job_side["factors"] if f["key"] == "d1_6th")
            text = topics["career"]["reconciliations"][0]["text"][0]
            if "the 6th house of service is well supported" in text:
                self.assertGreater(d1_6th["contribution"], 0, key)

    def test_a3_a4_varga_sentence_matches_the_birth_chart(self):
        topics, _ = self._life("diana")
        kids = topics["children"]["judgement"]
        self.assertEqual(kids["varga_case"], "agree")
        self.assertIn("agrees with the birth chart", kids["varga_note"][0])
        for key in ("diana", "jobs", "obama", "amitabh"):
            topics, _ = self._life(key)
            for t in topics.values():
                j = t.get("judgement")
                if j and j["varga_note"] and "rather than strong" in j["varga_note"][0]:
                    d1 = next(f for f in j["factors"] if f["key"].startswith("d1_"))
                    self.assertGreaterEqual(3 * d1["value"], 2.0, (key, t["key"]))
        amitabh, _ = self._life("amitabh")
        m = amitabh["marriage"]["judgement"]
        self.assertEqual(m["varga_case"], "mirror")
        self.assertIn("is supportive", m["varga_note"][0])
        self.assertIn("supports it", next(f for f in m["factors"] if f["key"] == "varga_d9")["text"][0])
        self.assertNotIn(m["label"], ("strong", "good"))

    def test_a5_gate_off_keeps_the_profile(self):
        married, _ = self._life("t33", gate=False, profile={"marital_status": "married"})
        self.assertEqual(married["marriage"]["branch"], "harmony")
        divorced, _ = self._life("t45", gate=False, profile={"marital_status": "divorced"})
        self.assertEqual(divorced["marriage"]["branch"], "companionship")

    def test_b1_raj_yoga_is_stricter(self):
        amitabh, _ = self._life("amitabh")
        raj = next(f for f in amitabh["career"]["judgement"]["factors"] if f["key"] == "raj_yoga")
        self.assertEqual(raj["value"], 0.5)
        self.assertIn("formed but not sound", raj["detail"])

    def test_b3_dhana_yoga_is_not_double_counted(self):
        for key in ("diana", "jobs", "obama", "amitabh"):
            topics, _ = self._life(key)
            f = next(x for x in topics["wealth"]["judgement"]["factors"] if x["key"] == "dhana_yoga")
            if f["value"] == 0.5:
                self.assertTrue(f["detail"].startswith("Dhana Yoga by"), key)

    def test_b4_jobs_saturn_is_split_between_job_and_business(self):
        topics, _ = self._life("jobs", gate=False)
        job = {f["key"]: f for f in topics["career"]["judgement_job_side"]["factors"]}
        biz = {f["key"]: f for f in topics["business"]["judgement"]["factors"]}
        self.assertTrue(job["lord6_strength"]["half"])                 # Saturn rules the 6th ...
        self.assertTrue(job["saturn"]["half"])
        self.assertTrue(biz["d1_7th"]["half"])                         # ... and the 7th for a Leo Lagna

    def test_b5_b7_new_factors_exist(self):
        topics, _ = self._life("obama")
        biz = {f["key"] for f in topics["business"]["judgement"]["factors"]}
        job = {f["key"] for f in topics["career"]["judgement_job_side"]["factors"]}
        health = {f["key"] for f in topics["health"]["judgement"]["factors"]}
        self.assertLessEqual({"lagna_lord_trade", "tenth_lord_in_7"}, biz)
        self.assertLessEqual({"lagna_lord_service", "tenth_lord_in_6"}, job)
        self.assertLessEqual({"lords_6_8", "malefic_in_lagna"}, health)
        for t in topics.values():
            for f in (t.get("judgement") or {}).get("factors", []):
                if f["key"] in ("lagna_lord_trade", "tenth_lord_in_7", "lagna_lord_service", "tenth_lord_in_6"):
                    self.assertEqual(f["weight"], 0.5)
                    self.assertIn("provisional", f["source"])

    def test_b6_planet_strength_mapping(self):
        jobs, _ = self._life("jobs")
        sun = next(f for f in jobs["career"]["judgement"]["factors"] if f["key"] == "sun")
        self.assertEqual((sun["value"], sun["text"][0]), (-0.5, "Sun is in an enemy's sign"))
        diana, _ = self._life("diana")
        jup = next(f for f in diana["children"]["judgement"]["factors"] if f["key"] == "jupiter")
        self.assertEqual(jup["value"], 0.0)
        self.assertIn("cancelled by Neecha Bhanga", jup["text"][0])

    def test_c1_c2_confidence(self):
        jobs, _ = self._life("jobs")
        self.assertIn("the Lagna sign changes with a 5-minute birth-time error",
                      jobs["career"]["judgement"]["confidence_reasons"])
        for key in ("diana", "obama", "jobs", "amitabh"):
            topics, _ = self._life(key)
            for t in topics.values():
                j = t.get("judgement")
                if j and sum(1 for f in j["factors"] if f["contribution"] != 0) < 3:
                    self.assertNotEqual(j["confidence"], "high", (key, t["key"]))

    def test_f1_promise_and_stability_are_reported(self):
        diana, _ = self._life("diana")
        j = diana["marriage"]["judgement"]
        self.assertIn(j["promise"]["label"], ("high", "moderate", "low"))
        self.assertIn(j["stability"]["label"], ("smooth", "uneven", "rough"))
        self.assertIn("promise", j["shape"][0])
        self.assertIn("path", j["shape"][0])


class EngineFixTests(TestCase):
    """Fixes before Phase 4 (28 Nov 2026): strength values, Mahapurusha factor, A4 cap, stability bands,
    time-sensitive half weights, benefic and Lagna-lord aspects in house scores."""

    FAMOUS = JudgementLayerTests.FAMOUS
    _life = JudgementLayerTests._life

    def test_fix1_strength_values_and_mercury_half_penalty(self):
        from unittest import mock
        from core.interpret import judge
        expected = {"exalted_combust": 0.5, "own_combust": 0.0, "neutral_combust": -0.5, "enemy_combust": -0.75,
                    "debilitated": -1.0, "debilitated_combust": -1.0, "enemy": -0.5, "debilitated_cancelled": 0.0}
        for state, value in expected.items():
            with mock.patch.object(judge, "strength_state", return_value=state):
                self.assertEqual(judge.strength_value(None, "Mars"), value, state)
        with mock.patch.object(judge, "strength_state", return_value="enemy_combust"):
            self.assertAlmostEqual(judge.strength_value(None, "Mercury"), -0.625)     # half of the -0.25 penalty
        with mock.patch.object(judge, "strength_state", return_value="exalted_combust"):
            self.assertAlmostEqual(judge.strength_value(None, "Mercury"), 0.75)
        for state, (en, hi) in judge.STRENGTH_LABEL.items():
            if state.endswith("_combust"):
                self.assertIn("combust", en)
                self.assertIn("अस्त", hi)
                self.assertTrue(en.split(" ")[0] in ("exalted", "in", "debilitated"), en)

    def test_fix2_mahapurusha_is_its_own_factor(self):
        from core.interpret.judge import weights
        self.assertEqual(weights()["topics"]["career"]["mahapurusha"]["weight"], 0.4)
        for key in ("diana", "obama", "jobs", "amitabh"):
            topics, _ = self._life(key)
            f = {x["key"]: x for x in topics["career"]["judgement"]["factors"]}
            self.assertIn("mahapurusha", f)
            self.assertNotIn("Yoga", f["raj_yoga"]["detail"] or "")    # no Ruchaka/Hamsa/... inside raj_yoga

    def test_fix3_mirror_cap_only_for_a_clearly_negative_house(self):
        for key in ("diana", "obama", "jobs", "amitabh", "t33", "t45"):
            topics, _ = self._life(key)
            for t in topics.values():
                j = t.get("judgement")
                if not j or j["varga_case"] != "mirror":
                    continue
                d1 = next(f for f in j["factors"] if f["key"].startswith("d1_"))
                self.assertLessEqual(d1["value"], -0.5, (key, t["key"]))

    def test_fix4_stability_bands(self):
        from core.interpret.judge import stability_label
        self.assertEqual([stability_label(x) for x in (0.25, 0.0, -0.25, -0.26, -0.75, -0.76)],
                         ["smooth", "steady", "steady", "uneven", "uneven", "rough"])
        topics, _ = self._life("diana")
        for t in topics.values():
            j = t.get("judgement")
            if j and j["stability"]["label"] == "steady":
                self.assertNotIn("path", j["shape"][0])

    def test_fix5_time_sensitive_factors_count_half(self):
        from core.interpret.judge import LAGNA_FREE, weights
        topics, _ = self._life("jobs")                 # Lagna at Leo 29.06: the sign flips with +5 minutes
        for t in topics.values():
            j = t.get("judgement")
            if not j:
                continue
            base = weights()["topics"][t["key"]]
            for f in j["factors"]:
                self.assertEqual(f["time_half"], f["key"] not in LAGNA_FREE, (t["key"], f["key"]))
                self.assertAlmostEqual(f["weight"], base[f["key"]]["weight"] * (0.5 if f["time_half"] else 1))
        diana, _ = self._life("diana")
        for t in diana.values():
            for f in (t.get("judgement") or {}).get("factors", []):
                if not f["key"].startswith("varga_"):
                    self.assertFalse(f["time_half"], (t["key"], f["key"]))

    def test_fix6_benefic_and_lagna_lord_aspects_count(self):
        import pytz
        from core.models import Kundali
        from core.pdf import kundali_report
        from core.utils.kundali_houses import houses as read_houses
        self._life("amitabh")
        k = Kundali.objects.get(name="amitabh")
        d = kundali_report.collect(k, pytz.timezone("Asia/Kolkata").localize(datetime(2026, 11, 28, 12)))
        names = kundali_report.ORDER
        h10 = read_houses({n: d["planets"][n]["sign"] for n in names}, {n: d["planets"][n]["lon"] for n in names},
                          d["asc_sign"], d["asc_lon"])[9]
        self.assertGreaterEqual(h10["parts"]["aspects"], 3)            # exalted Jupiter +2, Lagna lord Saturn +1
        self.assertIn("Jupiter's aspect, strong by sign", h10["text"][0])
        self.assertIn("The Lagna lord Saturn aspects this house", h10["text"][0])


class CompositionTests(TestCase):
    """Phase 4 (docs/engine-upgrade-plan.md), restructured after the final PDF review: one opening paragraph per
    topic (shape, best window, one remedy) and a short answer per question (direct answer, its own reason, one tip),
    in English and Hindi, with variants by chart hash and the plain-language and safety rules checked here."""

    CHARTS = dict(JudgementLayerTests.FAMOUS,
                  t17=("2009-04-14 07:20", 25.3176, 82.9739, "groom"),       # made-up test natives
                  t25=("2001-08-22 13:05", 26.8467, 80.9462, "bride"))
    PROFILES = {"t17": {"marital_status": "single", "has_children": "no", "occupation": "student"},
                "t25": {"marital_status": "single", "has_children": "no", "occupation": "private_job"},
                "t33": {"marital_status": "married", "has_children": "no", "occupation": "private_job"},
                "t45": {"marital_status": "divorced", "occupation": "business"}}
    FAMOUS = CHARTS
    _life = JudgementLayerTests._life
    _cache = {}

    def lives(self):
        if not CompositionTests._cache:
            for key in self.CHARTS:
                topics, _ = self._life(key, profile=self.PROFILES.get(key))
                CompositionTests._cache[key] = topics
        return CompositionTests._cache

    def answers(self):
        for key, topics in self.lives().items():
            for t in topics.values():
                for q in t["qa"]:
                    yield key, t, q

    def test_every_answer_is_short_and_every_topic_has_an_opening_in_both_languages(self):
        n = 0
        for key, t, q in self.answers():
            self.assertIn("para", q, (key, q["q"][0]))
            en, hi = q["para"]
            words = len(en.split())
            self.assertTrue(40 <= words <= 90, (key, q["qid"], words))      # final review 3
            self.assertRegex(hi, r"[ऀ-ॿ]", (key, q["qid"]))
            self.assertNotRegex(hi, r"[A-Za-z]{3,}", (key, q["qid"]))
            self.assertNotIn("{", en + hi, (key, q["qid"]))
            n += 1
        self.assertGreater(n, 350)
        for key, topics in self.lives().items():
            for t in topics.values():
                en, hi = t["opening"]
                self.assertRegex(hi, r"[ऀ-ॿ]", (key, t["key"]))
                self.assertNotRegex(hi, r"[A-Za-z]{3,}", (key, t["key"]))
                self.assertNotIn("{", en + hi, (key, t["key"]))

    def test_few_sentences_repeat_across_the_eight_charts(self):
        """Owner's decision (29 Nov 2026): at most 15% of all answer sentences may appear in two or more of the
        eight charts, and at most 11% of the reason and opening sentences. Direct answers and tips get 6 variants
        and one fact of the chart each; the figures at the time were 9.5% and 9.1%."""
        from core.interpret.compose import sentences
        rows = []                                   # (chart, sentence, is it a reason/opening sentence)
        for key, topics in self.lives().items():
            for t in topics.values():
                rows += [(key, s, True) for s in sentences(t["opening"][0]) if len(s.split()) >= 4]
                for q in t["qa"]:
                    ss = [s for s in sentences(q["para"][0]) if len(s.split()) >= 4]
                    rows += [(key, s, 0 < j < len(ss) - 1) for j, s in enumerate(ss)]
        seen = {}
        for key, s, _ in rows:
            seen.setdefault(s, set()).add(key)
        share = lambda rs: sum(1 for r in rs if len(seen[r[1]]) >= 2) / len(rs)
        self.assertLessEqual(share(rows), 0.15)
        self.assertLessEqual(share([r for r in rows if r[2]]), 0.11)


    def test_no_reason_cites_a_factor_pointing_the_wrong_way(self):
        checked = 0
        for key, t, q in self.answers():
            for c in q["para_meta"]["cited"]:
                checked += 1
                if c["role"] == "strength":
                    self.assertGreater(c["contribution"], 0, (key, q["qid"], c))
                else:
                    self.assertLess(c["contribution"], 0, (key, q["qid"], c))
        self.assertGreater(checked, 200)

    def test_at_most_one_technical_term_per_sentence_and_it_is_explained(self):
        from core.interpret.compose import TERMS, sentences, terms_in
        for key, t, q in self.answers():
            for s in sentences(q["para"][0]):
                found = terms_in(s)
                self.assertLessEqual(len(found), 1, (key, q["qid"], s))
                for term in found:
                    self.assertTrue(any(g.lower() in s.lower() for g in TERMS[term]), (key, q["qid"], term, s))

    def test_safety_words(self):
        import re
        from core.interpret.compose import BANNED_EN, BANNED_HI, guarantee_ok, sentences
        for key, t, q in self.answers():
            en, hi = q["para"]
            en = re.sub(r"Cancer", "", en)          # the sign name, not the illness
            for pat in BANNED_EN:
                self.assertNotRegex(en, re.compile(pat, re.I), (key, q["qid"]))
            for word in BANNED_HI:
                self.assertNotIn(word, hi, (key, q["qid"]))
            for s in sentences(en):
                self.assertTrue(guarantee_ok(s), (key, q["qid"], s))
            if t["key"] == "health":
                self.assertNotIn("promise", en.lower(), (key, q["qid"]))
                self.assertNotIn("वादा", hi)
            if t["key"] == "children":
                self.assertNotRegex(en.lower(), r"no children|childless|cannot have")
            if q["qid"] in ("marriage.strain", "marriage.life"):
                self.assertNotRegex(en.lower(), r"\bseparation will|will separate|will break")

    def test_each_topic_names_one_remedy_in_its_opening_and_it_disclaims_a_guarantee(self):
        from core.interpret.compose import remedy_sentences, sentences
        for key, topics in self.lives().items():
            for t in topics.values():
                last = sentences(t["opening"][0])[-1]
                self.assertIn("tradition", last.lower(), (key, t["key"]))
                self.assertRegex(last, r"guarantee", (key, t["key"]))
                self.assertEqual(len(remedy_sentences(t["opening"][0])), 1, (key, t["key"]))
                for q in t["qa"]:
                    self.assertEqual(remedy_sentences(q["para"][0]), [], (key, q["qid"]))

    def test_library_fragments_have_hindi_and_3_to_4_variants(self):
        import json
        from pathlib import Path
        from core.interpret import compose
        folder = Path(compose.__file__).resolve().parent / "templates"

        def pairs(node, path):
            if isinstance(node, list) and len(node) == 2 and all(isinstance(x, str) for x in node):
                yield path, node
            elif isinstance(node, list):
                for i, x in enumerate(node):
                    yield from pairs(x, f"{path}[{i}]")
            elif isinstance(node, dict):
                for k, v in node.items():
                    if not k.startswith("_"):
                        yield from pairs(v, f"{path}.{k}")
        count = 0
        import re
        for f in folder.glob("*.json"):
            data = json.loads(f.read_text(encoding="utf-8"))
            for path, (en, hi) in pairs(data, f.stem):
                count += 1
                if re.sub(r"\{[^}]+\}", "", en).strip(" ,.;:"):
                    self.assertRegex(hi, r"[ऀ-ॿ]", path)
        self.assertGreater(count, 400)
        frames = json.loads((folder / "frames.json").read_text(encoding="utf-8"))
        for fam, lst in frames["direct"].items():                 # owner's decision: 5-6 direct-answer variants
            self.assertGreaterEqual(len(lst), 5, fam)
            for en, hi in lst:                                     # final v2 review 1: the answer simply starts
                self.assertNotIn(en, ("Here is the answer: {a}", "The direct answer: {a}"))
                self.assertFalse(hi.startswith(("उत्तर यह है", "सीधा उत्तर:")), hi)
        self.assertGreaterEqual(len(frames["tip_time"]), 5)
        for key, node in frames.items():
            if key.startswith("_"):
                continue
            lists = node.values() if isinstance(node, dict) else [node]
            for lst in lists:
                self.assertTrue(3 <= len(lst) <= 24, key)
        topics = json.loads((folder / "topics.json").read_text(encoding="utf-8"))
        for topic, by in topics["consequence"].items():
            for st, lst in by.items():
                self.assertTrue(3 <= len(lst) <= 4, (topic, st))

    def test_variant_choice_is_stable_and_differs_between_charts(self):
        lives = self.lives()
        a = next(q for q in lives["diana"]["marriage"]["qa"] if q["qid"] == "marriage.life")["para"][0]
        CompositionTests._cache = {}
        b = next(q for q in self.lives()["diana"]["marriage"]["qa"] if q["qid"] == "marriage.life")["para"][0]
        self.assertEqual(a, b)
        firsts = {next(q for q in t["marriage"]["qa"] if q["qid"] == "marriage.life")["para"][0].split(":")[0]
                  for t in self.lives().values()}
        self.assertGreater(len(firsts), 2)

    def test_promise_and_stability_are_in_the_opening(self):
        diana = self.lives()["diana"]
        j = diana["marriage"]["judgement"]
        words = {"high": ("high",), "moderate": ("moderate", "fair"), "low": ("modest",)}[j["promise"]["label"]]
        self.assertTrue(any(w in diana["marriage"]["opening"][0] for w in words))
        for key, topics in self.lives().items():          # said once: never again inside an answer
            for t in topics.values():
                for q in t["qa"]:
                    self.assertNotRegex(q["para"][0], r"(holds|carries) (a|an|only a) \w+ promise", (key, q["qid"]))

    def test_pdf_prints_the_paragraph_and_the_page_keeps_the_short_answer(self):
        import inspect
        from core.pdf import kundali_report
        self.assertIn('q.get("para")', inspect.getsource(kundali_report._chapter_answers))
        self.assertIn('t.get("opening")', inspect.getsource(kundali_report._chapter_answers))


class ReportSectionsTests(TestCase):
    """Phase 5: love vs arranged, the partner's work and direction, job timing, exam years, "Your time right now",
    the 12-month forecast, the personal remedies page, "Your past" and the Top 10 front page. The free page keeps
    the short answers plus a one-line teaser; the rest is in the paid PDF only."""

    FAMOUS = CompositionTests.CHARTS
    PROFILES = CompositionTests.PROFILES

    def _full(self, key):
        import pytz
        from core.kundali_calculator import KundaliCalculator
        from core.models import Kundali
        from core.pdf import kundali_report
        from core.utils.geo import localize_birth, timezone_for
        from core.view_kundali import save_dashas_to_database
        when, lat, lon, kind = self.FAMOUS[key]
        tz = timezone_for(lat, lon)
        local = localize_birth(datetime.strptime(when, "%Y-%m-%d %H:%M"), tz, lon)
        d = KundaliCalculator(local, lat, lon, local.utcoffset().total_seconds() / 3600).calculate_all_data()
        k = Kundali.objects.create(name=key, birth_date=local.replace(tzinfo=None), birth_place=key, birth_lat=lat,
                                   birth_lon=lon, birth_timezone=tz, kundali_type=kind,
                                   planetary_positions=d["d1_chart"], divisional_charts=d["divisional_charts"],
                                   houses=d["houses"], ascendant=d["ascendant"], dashas=d["structured_dashas"],
                                   **(self.PROFILES.get(key) or {}))
        save_dashas_to_database(k, d["structured_dashas"])
        now = pytz.timezone("Asia/Kolkata").localize(datetime(2026, 11, 28, 12))
        data = kundali_report.collect(k, now)
        return kundali_report.life_answers(k, data, now), data, k

    def _qids(self, life):
        return {q.get("qid"): (t, q) for t in life["topics"] for q in t["qa"]}

    def test_new_marriage_questions_follow_the_life_stage(self):
        life, _, _ = self._full("t25")                       # single, 25
        q = self._qids(life)
        self.assertIn(q["marriage.love"][1]["state"], ("love", "arranged", "either"))
        for qid in ("marriage.love", "marriage.spouse_work", "marriage.direction"):
            self.assertIn("para", q[qid][1], qid)
        married, _, _ = self._full("t33")                    # married: no "love or arranged" question
        self.assertNotIn("marriage.love", self._qids(married))

    def test_job_timing_and_exam_years(self):
        life, _, _ = self._full("t25")
        q = self._qids(life)
        self.assertIn("career.jobs", q)
        self.assertIn("career.exams", q)
        years = q["career.exams"][1]["facts"].get("years")
        if years:
            for y in years[0].replace(" and ", ", ").split(", "):
                self.assertGreaterEqual(int(y), 2027)       # 2026 is nearly over on the report date
                self.assertGreaterEqual(int(y) - 2001, 18)
        old, _, _ = self._full("amitabh")
        self.assertNotIn("career.exams", self._qids(old))
        self.assertNotIn("career.jobs", self._qids(old))     # legacy stage

    def test_sections_are_complete_in_both_languages(self):
        life, data, _ = self._full("t25")
        sec = life["sections"]
        self.assertEqual(len(sec["top10"]), 10)
        for item in sec["top10"]:
            self.assertTrue(item["a"][0] and item["a"][1], item["qid"])
            self.assertRegex(item["a"][1], r"[ऀ-ॿ]")
        en, hi = sec["now"]
        self.assertIn(i18n_planet(data["current"]["md"]["planet"]), en)
        self.assertRegex(hi, r"[ऀ-ॿ]")
        self.assertEqual(len(sec["forecast"]), 12)
        months = [(r["year"], r["month"]) for r in sec["forecast"]]
        self.assertEqual(months[0], (2026, 11))
        self.assertEqual(len(set(months)), 12)
        for row in sec["forecast"]:
            self.assertIn(row["rating"], ("good", "mixed", "careful"))
            self.assertRegex(row["text"][1], r"[ऀ-ॿ]")
        for row in sec["past"]:
            self.assertGreaterEqual(row["age"][0], 15)
            self.assertLessEqual(row["end"], datetime(2026, 11, 28, 12))

    def test_gemstones_only_for_lagna_lord_yogakaraka_and_strong_benefics(self):
        from core.interpret import sections
        for key in ("diana", "jobs", "amitabh", "t25", "t45"):
            life, _, _ = self._full(key)
            rem = life["sections"]["remedies"]
            self.assertIn("Consult a qualified astrologer", rem["caution"][0])
            self.assertIn("not a guarantee", rem["caution"][0])
            self.assertTrue(rem["gems"])
            for g in rem["gems"]:
                self.assertNotIn(g["planet"], ("Rahu", "Ketu"))
                if g["planet"] == "Saturn":
                    self.assertTrue(g["extra_caution"])
            for row in rem["support"]:
                self.assertIn(row["planet"], sections.BEEJ)

    def test_safety_in_the_new_sections(self):
        import re
        from core.interpret.compose import BANNED_EN, guarantee_ok, sentences
        for key in ("diana", "t25", "t45"):
            life, _, _ = self._full(key)
            sec = life["sections"]
            texts = [sec["now"][0]] + [r["text"][0] for r in sec["forecast"]] + [r["text"][0] for r in sec["past"]]
            texts += [r["line"][0] for r in sec["remedies"]["support"]] + [sec["remedies"]["caution"][0],
                                                                         sec["remedies"]["note"][0]]
            for text in texts:
                text = re.sub(r"Cancer", "", text)
                for pat in BANNED_EN:
                    self.assertNotRegex(text, re.compile(pat, re.I))
                for s in sentences(text):
                    self.assertTrue(guarantee_ok(s), s)
                self.assertNotIn("the the", text)

    def test_free_page_shows_short_answers_and_a_teaser_only(self):
        res = self.client.post("/kundali/generate", {"name": "Sample", "birth_date": "2000-05-15",
                                                     "birth_time": "10:30", "lat": "25.3176", "lon": "82.9739",
                                                     "timezone": "Asia/Kolkata", "kundali_type": "bride"})
        page = self.client.get(res["Location"])
        self.assertContains(page, 'class="muted teaser"')
        html = page.content.decode()
        self.assertIn("Your Top 10 Answers", html)            # the questions, most answers locked (decisions 75)
        self.assertIn("Your answer is in the report", html)
        self.assertNotIn("The next 12 months", html)
        self.assertNotIn("Mantra (108 times", html)
        self.assertNotIn("main planetary period", html)       # no paragraph text on the free page


def i18n_planet(p):
    from core.pdf import i18n
    return i18n.planet(p, "en")


class CalibrationTests(TestCase):
    """Phase 6: the calibration set and harness (calibration/charts.json, calibration/run.py)."""

    def _run(self):
        import importlib.util
        from pathlib import Path
        spec = importlib.util.spec_from_file_location(
            "calibration_run", Path(__file__).resolve().parent.parent / "calibration" / "run.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod

    def test_dev_charts_file_is_aa_or_a_with_dated_events(self):
        import json
        from pathlib import Path
        data = json.loads((Path(__file__).resolve().parent.parent / "calibration" / "charts.json")
                          .read_text(encoding="utf-8"))
        charts = data["charts"]
        self.assertEqual(len(charts), 27)                    # dev set; 15 more are held out (README.md)
        self.assertGreaterEqual(sum(1 for c in charts if c["group"] == "indian"), 10)
        self.assertEqual(len({c["key"] for c in charts}), len(charts))
        topics = {"marriage", "career", "business", "wealth", "children", "property", "education", "foreign",
                  "health", "rivals"}
        for c in charts:
            self.assertIn(c["rodden"], ("AA", "A"), c["key"])
            datetime.strptime(c["birth"]["local"], "%Y-%m-%d %H:%M")
            self.assertTrue(c["sources"]["astrotheme"] and c["sources"]["wikipedia"], c["key"])
            scored = [e for e in c["events"] if e["event_type"] in ("positive", "setback")]
            self.assertGreaterEqual(len(scored), 3, c["key"])
            for e in c["events"]:
                datetime.strptime(e["date"], "%Y-%m-%d")
                self.assertIn(e["topic"], topics, (c["key"], e))
                self.assertIn(e["event_type"], ("positive", "setback", "death"), (c["key"], e))
        self.assertGreater(sum(1 for c in charts if any(e["event_type"] == "setback" for e in c["events"])), 20)

    def test_helpers(self):
        run = self._run()
        lo, hi = datetime(2000, 1, 1), datetime(2010, 1, 1)
        wins = [(datetime(2000, 1, 1), datetime(2005, 1, 1), 2), (datetime(2004, 1, 1), datetime(2006, 1, 1), 3)]
        self.assertAlmostEqual(run.coverage(wins, lo, hi), 0.6, places=2)
        self.assertTrue(run.inside(datetime(2004, 6, 1), wins))
        self.assertAlmostEqual(run.binom_p(0, 10, 0.3), 1.0)
        self.assertLess(run.binom_p(10, 10, 0.3), 0.001)

    def test_one_chart_scores_end_to_end(self):
        import json
        from pathlib import Path
        import pytz
        run = self._run()
        charts = json.loads((Path(__file__).resolve().parent.parent / "calibration" / "charts.json")
                            .read_text(encoding="utf-8"))["charts"]
        diana = next(c for c in charts if c["key"] == "diana")
        rows, verdicts = run.score_chart(diana, pytz.timezone("Asia/Kolkata").localize(run.REPORT_DATE))
        self.assertEqual(len(rows), 4)                      # the death is never scored
        for row in rows:
            self.assertIn(row["hit"], (True, False))
            self.assertTrue(0 <= row["coverage"] <= 1)
        self.assertIn("marriage", verdicts)

    # The held-out file name is built here, not written out, so this test does not trip its own scan.
    HOLDOUT = "holdout" + ".json"

    def test_nothing_but_run_py_names_the_holdout_file(self):
        """No code or config may point at the held-out set; calibration/run.py names it once, in SETS, and reads
        it only through load_charts("holdout")."""
        from pathlib import Path
        root = Path(__file__).resolve().parent.parent
        skip_dirs = {".git", "__pycache__", "node_modules", "staticfiles", ".venv", "venv", "env"}
        code = {".py", ".json", ".toml", ".cfg", ".ini", ".yml", ".yaml", ".txt", ".sh", ".ps1", ".bat", ".js",
                ".html", ".env"}
        found = []
        for path in root.rglob("*"):
            if any(part in skip_dirs for part in path.relative_to(root).parts) or not path.is_file():
                continue
            if path.suffix.lower() not in code and path.name not in ("Procfile", ".env"):
                continue
            if path.name == self.HOLDOUT or path.stat().st_size > 5_000_000:
                continue
            try:
                text = path.read_text(encoding="utf-8")
            except (UnicodeDecodeError, OSError):
                continue
            n = text.count(self.HOLDOUT)
            if n:
                found.append((path.relative_to(root).as_posix(), n))
        self.assertEqual(found, [("calibration/run.py", 1)])
        src = (root / "calibration" / "run.py").read_text(encoding="utf-8")
        line = next(l for l in src.splitlines() if self.HOLDOUT in l)
        self.assertTrue(line.lstrip().startswith('"holdout": ("calibration/' + self.HOLDOUT), line)

    def _opened_by_main(self, argv):
        """Run run.main(argv) with scoring stubbed out and return every file path it opened."""
        import builtins
        import io
        import sys
        import tempfile
        import types
        from pathlib import Path
        from unittest import mock
        run = self._run()
        opened, real_open, real_path_open = [], io.open, Path.open
        def spy(file, *a, **k):
            opened.append(str(file))
            return real_open(file, *a, **k)
        def path_spy(self, *a, **k):
            opened.append(str(self))
            return real_path_open(self, *a, **k)
        stub = types.ModuleType("sample_reports")
        stub.setup = lambda: None
        with tempfile.TemporaryDirectory() as tmp, \
                mock.patch.dict(sys.modules, {"sample_reports": stub}), \
                mock.patch.object(run, "score_chart", lambda c, now: ([], {})), \
                mock.patch.object(io, "open", spy), mock.patch.object(builtins, "open", spy), \
                mock.patch.object(Path, "open", path_spy), \
                mock.patch("sys.stdout", io.StringIO()):
            run.main(argv + ["--out", str(Path(tmp) / "t.md"), "--json", str(Path(tmp) / "r.json")])
        return [Path(p).name for p in opened]

    def test_holdout_is_read_only_with_set_holdout(self):
        dev_default = self._opened_by_main([])
        self.assertIn("charts.json", dev_default)
        self.assertNotIn(self.HOLDOUT, dev_default)
        self.assertNotIn(self.HOLDOUT, self._opened_by_main(["--set", "dev"]))
        held = self._opened_by_main(["--set", "holdout"])
        self.assertIn(self.HOLDOUT, held)
        self.assertNotIn("charts.json", held)
        with self.assertRaises(ValueError):
            self._run().load_charts("all")


class PlaceOfBirthTests(TestCase):
    """Final review 1: the place of birth must print as entered and never be the person's name."""

    def test_order_flow_prints_the_entered_place(self):
        import pytz
        from unittest import mock
        from core.models import Kundali
        from core.pdf import kundali_report as kr
        u = User.objects.create_user("pl", "pl@example.com", "x-pass-12345")
        self.client.force_login(u)
        res = self.client.post("/kundali/generate", dict(name="Asha Verma", birth_date="1990-05-17", birth_time="10:30",
                                                          birth_place="Lusiana, Italy", lat=45.7833, lon=11.5833,
                                                          timezone="Europe/Rome"))
        self.assertEqual(res.status_code, 302)
        k = Kundali.objects.get(user=u, name="Asha Verma")
        self.assertEqual(k.birth_place, "Lusiana, Italy")
        pdf = mock.MagicMock()
        now = pytz.timezone("Asia/Kolkata").localize(datetime(2026, 11, 28, 12))
        kr._chapter_birth(pdf, k, kr.collect(k, now), "en")
        rows = dict(pdf.kv_table.call_args_list[0].args[0])
        self.assertEqual(rows["Place of birth"], "Lusiana, Italy")
        self.assertNotEqual(rows["Place of birth"], k.name)

    def test_place_never_equals_the_name(self):
        import sys
        from pathlib import Path
        from types import SimpleNamespace
        from core.pdf import kundali_report as kr
        k = SimpleNamespace(name="Test Native 25", birth_place="Test Native 25", birth_lat=26.8467, birth_lon=80.9462)
        self.assertEqual(kr.birth_place_text(k), "26.8467°, 80.9462°")
        k.birth_place = ""
        self.assertEqual(kr.birth_place_text(k), "26.8467°, 80.9462°")
        k.birth_place = "Lucknow, India"
        self.assertEqual(kr.birth_place_text(k), "Lucknow, India")
        sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
        import sample_natives as sn
        for key, name, *_ in sn.ALL:
            self.assertTrue(sn.PLACES.get(key), key)
            self.assertNotEqual(sn.PLACES[key], name, key)
        src = (Path(__file__).resolve().parent.parent / "scripts" / "sample_reports.py").read_text(encoding="utf-8")
        self.assertNotIn("birth_place=name", src)


class FinalReviewTests(TestCase):
    """The final PDF review (Nov 2026) of sonia.pdf and young25.pdf: windows, repetition, reasons, the age gate at
    60+ and 70+, plain words in the forecast and "You at a Glance". Sonia Gandhi's birth data is from the dev
    calibration set (calibration/charts.json); the test natives are made up."""

    CHARTS = {"sonia": ("1946-12-09 21:30", 45.7833, 11.5833, "bride"),
              "amitabh": JudgementLayerTests.FAMOUS["amitabh"], "jobs": JudgementLayerTests.FAMOUS["jobs"],
              "t17": CompositionTests.CHARTS["t17"], "t25": CompositionTests.CHARTS["t25"]}
    FAMOUS = CHARTS
    PROFILES = CompositionTests.PROFILES
    _life = JudgementLayerTests._life
    _cache = {}

    def lives(self):
        if not FinalReviewTests._cache:
            for key in self.CHARTS:
                FinalReviewTests._cache[key] = self._life(key, profile=self.PROFILES.get(key))[1]
        return FinalReviewTests._cache

    def metrics(self, key):
        import importlib.util
        from pathlib import Path
        spec = importlib.util.spec_from_file_location(
            "report_metrics", Path(__file__).resolve().parent.parent / "scripts" / "report_metrics.py")
        rm = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(rm)
        when = datetime.strptime(self.CHARTS[key][0], "%Y-%m-%d %H:%M")
        return rm.review_metrics(self.lives()[key], when, datetime(2026, 11, 28, 12))

    def test_acceptance_metrics_are_zero(self):
        for key in self.CHARTS:
            m = self.metrics(key)
            self.assertLessEqual(m["top10_window_max"], 2, key)
            self.assertEqual(m["repeated_in_topic"], [], key)
            self.assertEqual(m["remedy_count_off"], [], key)
            self.assertEqual(m["smooth_conflicts"], [], key)
            self.assertEqual(m["senior_questions"], [], key)

    def test_windows_are_single_sub_periods_best_first_and_at_most_two(self):
        for key, life in self.lives().items():
            for t in life["topics"]:
                for w in t.get("windows", []):
                    self.assertEqual(len(w["ads"]), 1, (key, t["key"], w))     # never several merged
                    years = (datetime.fromisoformat(w["end"]) - datetime.fromisoformat(w["start"])).days / 365.25
                    self.assertLessEqual(years, 3.5, (key, t["key"], w))      # the longest Antardasha is 3y 4m
                self.assertLessEqual(len(t.get("windows", [])), 2, (key, t["key"]))

    def test_top10_reuses_no_window_more_than_twice(self):
        from collections import Counter
        for key, life in self.lives().items():
            top = life["sections"]["top10"]
            self.assertEqual(len(top), 10, key)
            uses = Counter(item["window"] for item in top if item.get("window"))
            self.assertLessEqual(max(uses.values(), default=0), 2, key)

    def test_a_health_care_window_used_elsewhere_is_reconciled(self):
        from core.interpret import compose
        checked = 0
        for key, life in self.lives().items():
            for t in life["topics"]:
                meta = t.get("opening_meta") or {}
                if t["key"] == "health" or not meta.get("windows"):
                    continue
                health = {w for x in life["topics"] if x["key"] == "health" for w in
                          (x.get("opening_meta") or {}).get("windows", [])}
                if meta["windows"][0] in health:
                    checked += 1
                    self.assertRegex(t["opening"][0], r"extra care with health|Health asks for extra care",
                                     (key, t["key"]))
            self.assertTrue(compose.health_keys)
        self.assertGreater(checked, 0)

    def test_reasons_are_their_own_sentences(self):
        glue = re.compile(r"; (since|mainly because|chiefly because|because|and the main reason|which rests mostly)")
        for key, life in self.lives().items():
            for t in life["topics"]:
                for q in t["qa"]:
                    if q.get("para"):
                        self.assertNotRegex(q["para"][0], glue, (key, q["qid"]))
            for item in life["sections"]["top10"]:
                self.assertNotRegex(item["a"][0], glue, (key, item["qid"]))

    def test_pace_reason_is_the_timing_indicator(self):
        life = self.lives()["t25"]
        q = next(q for t in life["topics"] for q in t["qa"] if q.get("qid") == "marriage.pace")
        second = q["para"][0].split(". ")[1]
        self.assertRegex(second, r"signs? (pointing to|for|points to)|Neither the usual signs", q["para"][0])
        self.assertNotIn("unfriendly", second)

    def test_60_plus_and_70_plus_questions(self):
        sonia = {t["key"]: t for t in self.lives()["sonia"]["topics"]}          # 79, no profile given
        self.assertEqual(sonia["marriage"]["branch"], "family_harmony")
        text = " ".join(q["q"][0] + " " + q["para"][0] for t in sonia.values() for q in t["qa"] if q.get("para"))
        for phrase in ("Competitive examinations", "supports marriage or", "If you have children",
                       "start or expand", "Kundali Milan"):
            self.assertNotIn(phrase, text)
        self.assertIn("grandchildren", text)
        self.assertIn("what you have built", text)
        top = self.lives()["sonia"]["sections"]["top10"]
        self.assertEqual(top[0]["qid"], "dashas.md")
        self.assertFalse({"marriage.love", "rivals.exams", "career.exams"} & {i["qid"] for i in top})
        young = {q.get("qid") for t in self.lives()["t25"]["topics"] for q in t["qa"]}
        self.assertIn("rivals.exams", young)                                    # under 60: still asked

    def test_plain_words_in_the_forecast_past_and_glance(self):
        from core.pdf import kundali_report
        for key, life in self.lives().items():
            sec = life["sections"]
            for row in sec["forecast"]:
                self.assertNotRegex(row["text"][0], r"\d+(st|nd|rd|th) house matters", (key, row["text"][0]))
            for row in sec["past"]:
                self.assertNotRegex(row["text"][0], r"age (\d+)-\1\b", (key, row["text"][0]))
                self.assertIn(" period, ", row["text"][0])
                self.assertNotRegex(row["text"][0], r"\w+/\w+:|under \w+ and \w+:")
            glance = {i["key"]: i["text"][0] for i in life["personality"]}
            self.assertNotIn("(Jupiter, the 9th or 12th house, or Ketu)", glance["spiritual"])
            self.assertNotRegex(glance["appearance"], r"\b(Sun|Moon|Mars|Mercury|Jupiter|Venus|Saturn|Rahu|Ketu) in "
                                                     r"the Lagna also colour the")
        self.assertIn("counted from your rising sign", kundali_report.SECTION_WORDS["en"]["now_intro"])

    def test_wording_fixes(self):
        for key, life in self.lives().items():
            for t in life["topics"]:
                texts = [t.get("opening", ("", ""))[0]] + [q["para"][0] for q in t["qa"] if q.get("para")]
                for x in texts:
                    self.assertNotIn("Watch the stretch", x, key)
                    self.assertNotRegex(x, r"\b1 other\b|\b1 more\b", key)
                    self.assertNotIn(",,", x, key)
                for q in t["qa"]:
                    if q.get("qid") == "marriage.partner":
                        self.assertNotRegex(q["para"][0], r"dependable and \w+ and", key)
                    if q.get("qid") == "marriage.mangal" and q.get("state") in ("cancelled", "low", "present"):
                        self.assertIn("counted from", q["para"][0], key)


class AppearanceWordingTests(TestCase):
    """Owner's rule (29 Nov 2026): appearance text names only height, build/frame, face, complexion, eyes and hair,
    never an intimate part of the body, in English or Hindi; the face is always named explicitly."""

    def test_banned_words_are_caught(self):
        from core.interpret.compose import appearance_ok
        for bad in ("a slim waist", "broad chest", "full hips", "strong thighs", "a curvy figure", "breasts"):
            self.assertFalse(appearance_ok(bad, "en"), bad)
        for bad in ("पतली कमर", "चौड़ी छाती", "सुडौल देह", "वक्ष", "जाँघें"):
            self.assertFalse(appearance_ok(bad, "hi"), bad)
        self.assertTrue(appearance_ok("a round face with soft features and a medium build", "en"))
        self.assertTrue(appearance_ok("गोल चेहरा, कोमल नैन-नक्श और मध्यम देह", "hi"))

    def test_all_twelve_lagna_descriptions(self):
        from core.interpret.compose import appearance_ok
        from core.utils.life_questions import LAGNA_TRAITS
        self.assertEqual(len(LAGNA_TRAITS), 12)
        for n, (en, hi) in enumerate(LAGNA_TRAITS):
            looks_en, looks_hi = en.split(";")[0], hi.split(";")[0]
            self.assertTrue(appearance_ok(en, "en"), (n, en))
            self.assertTrue(appearance_ok(hi, "hi"), (n, hi))
            self.assertRegex(looks_en, r"\bface\b", (n, en))              # named explicitly, never "soft, round features"
            self.assertRegex(looks_en, r"\b(build|frame)\b", (n, en))
            self.assertIn("चेहरा", looks_hi, (n, hi))
            self.assertRegex(looks_hi, r"देह|ढाँचा", (n, hi))
            self.assertNotRegex(looks_en, r"^(soft|sturdy|slim|lean|tall|neat|balanced|dignified|intense|active),",
                                (n, en))
        self.assertTrue(LAGNA_TRAITS[3][0].startswith("a round face with soft features"))
        self.assertTrue(LAGNA_TRAITS[3][1].startswith("गोल चेहरा, कोमल नैन-नक्श"))

    def test_you_at_a_glance_appearance_on_real_charts(self):
        from core.interpret.compose import appearance_ok
        for key, life in FinalReviewTests().lives().items():
            item = next(i for i in life["personality"] if i["key"] == "appearance")
            self.assertTrue(appearance_ok(item["text"][0], "en"), (key, item["text"][0]))
            self.assertTrue(appearance_ok(item["text"][1], "hi"), (key, item["text"][1]))
            self.assertIn("face", item["text"][0], key)


class ReportRepetitionTests(TestCase):
    """Final v2 review (29 Nov 2026): inside one report no opener or frame more than 3 times and the age at most
    twice; 60+ tips fit the age; the promise names the real weakness; long house names once per topic; the Hindi PDF
    has no English outside intentional bilingual headings and few uses of "समर्थन"."""

    lives = FinalReviewTests.lives
    CHARTS = FinalReviewTests.CHARTS
    FAMOUS = FinalReviewTests.CHARTS
    PROFILES = FinalReviewTests.PROFILES
    _life = JudgementLayerTests._life
    _cache = FinalReviewTests._cache

    @staticmethod
    def _template_re(en):
        parts = re.split(r"\{[A-Za-z_0-9]+\}", en)
        return re.compile("".join(re.escape(x) + ("(.+?)" if i < len(parts) - 1 else "") for i, x in enumerate(parts)),
                          re.I)

    def test_no_opener_or_frame_more_than_three_times_and_age_at_most_twice(self):
        import json
        from collections import Counter
        from core.interpret import compose
        frames = json.loads((compose.TEMPLATES / "frames.json").read_text(encoding="utf-8"))
        templates = [en for fam in frames["direct"].values() for en, _ in fam]
        for key in ("reason_pos", "reason_neg", "when_reason", "favour", "tip_time", "tip_fact", "tip_lord",
                    "tip_stage", "tip_short", "direct_detail", "house_fact"):
            templates += [en for en, _ in frames[key]]
        middle = {en for en, _ in frames["direct_detail"]}           # clauses inside a sentence; the rest open it
        # only templates with enough fixed text to be recognised in a sentence
        templates = sorted({t for t in templates if len(re.sub(r"\{[^}]+\}", "", t).strip(" ,.:;")) >= 6})
        openers = {compose._opener(t) for t in (en for fam in frames["direct"].values() for en, _ in fam)} - {""}
        for chart, life in self.lives().items():
            sents = [x.rstrip(".") for t in life["topics"] for q in t["qa"] if q.get("para")
                     for x in compose.sentences(q["para"][0])]
            fixed = lambda t: len(re.sub(r"\{[^}]+\}", "", t))
            regex = {t: self._template_re(t) for t in templates}
            uses = Counter()
            for x in sents:                               # each sentence counts for its most specific template
                hits = [t for t in templates if (regex[t].search(x) if t in middle or t.startswith("{")
                                                 else regex[t].match(x))]
                if hits:
                    uses[max(hits, key=fixed)] += 1
            for tpl, n in uses.items():
                self.assertLessEqual(n, 3, (chart, tpl))
            for op in openers:                            # "In short", "Going by the chart", every "Yes ..."
                n = sum(1 for x in sents if re.match(re.escape(op) + r"[ ,:]", x.lower()))
                self.assertLessEqual(n, 3, (chart, op))
            text = " ".join(sents)
            ages = Counter(re.findall(r"\b[Aa]t (\d+)\b", text))
            self.assertLessEqual(max(ages.values(), default=0), 2, (chart, ages))

    def test_sixty_plus_tips_fit_the_age(self):
        sonia = self.lives()["sonia"]
        text = " ".join(q["para"][0] for t in sonia["topics"] for q in t["qa"] if q.get("para"))
        for phrase in ("down payment", "ask for the raise", "people you report to", "employers with offices",
                       "Pick training", "plan to buy"):
            self.assertNotIn(phrase, text)
        young = " ".join(q["para"][0] for t in self.lives()["t25"]["topics"] for q in t["qa"] if q.get("para"))
        self.assertNotIn("stage of life", young)                 # only on a 60+ age-band tip

    def test_promise_names_the_sign_when_dignity_is_the_weakness(self):
        from core.interpret.compose import lord_place
        for chart, life in self.lives().items():
            for t in life["topics"]:
                op = (t.get("opening") or ("",))[0]
                m = re.search(r"(held back by|set by|with) (the )?(\w+) in your (\d+)(st|nd|rd|th) house", op)
                if m:
                    self.assertIn(int(m.group(4)), (6, 8, 12), (chart, t["key"], op[:160]))
                self.assertNotRegex(op, r"held down by", (chart, t["key"]))
        t25 = {t["key"]: t for t in self.lives()["t25"]["topics"]}
        self.assertIn("Venus in Cancer, an unfriendly sign", t25["marriage"]["opening"][0])
        self.assertTrue(callable(lord_place))

    def test_long_house_name_once_per_topic(self):
        from core.interpret.compose import HOUSE_MEANING, _ord, HI_ORD
        for chart, life in self.lives().items():
            for t in life["topics"]:
                for i in (0, 1):
                    text = " ".join(([t["opening"][i]] if t.get("opening") else []) +
                                    [q["para"][i] for q in t["qa"] if q.get("para")])
                    for n in range(1, 13):
                        full = (f"{_ord(n)} house of {HOUSE_MEANING[n][0]}" if i == 0 else
                                f"{HOUSE_MEANING[n][1]} के {HI_ORD[n]} भाव")
                        self.assertLessEqual(text.count(full), 1, (chart, t["key"], full))

    def test_hindi_pdf_has_no_english_outside_bilingual_headings(self):
        import pytz
        from unittest import mock
        from fpdf import FPDF
        from core.pdf import kundali_report as kr
        _, _, k = ReportSectionsTests._full(ReportSectionsTests(), "t25")
        drawn, real = [], {n: getattr(FPDF, n) for n in ("cell", "multi_cell", "text", "write")}

        def spy(name):
            def f(self, *a, **kw):
                txt = kw.get("text", kw.get("txt"))
                if txt is None:
                    txt = next((x for x in a if isinstance(x, str)), "")
                if not kw.get("dry_run"):
                    drawn.append(str(txt))
                return real[name](self, *a, **kw)
            return f
        now = pytz.timezone("Asia/Kolkata").localize(datetime(2026, 11, 28, 12))
        with mock.patch.multiple(FPDF, **{n: spy(n) for n in real}):
            kr.build(k, lang="hi", licensee="Buyer", email="buyer@example.com", order_ref="ORD", now=now)
        # the customer's own details, the time zone, the bilingual planet headings ("चन्द्र · Moon") and the
        # Jagannatha Hora option name quoted so a reader can find it there
        allowed = {"Buyer", "buyer", "example", "com", "ORD", "UTC", "Asia", "Kolkata", "t25", "Traditional",
                   "Parasara", "Lagna", "Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu",
                   "Ketu", "Varanasi", "Panchang"}            # the brand name stays in English (owner's rule)
        bad = [t for t in drawn for w in re.findall(r"[A-Za-z]{3,}", t) if w not in allowed]
        self.assertEqual(bad, [])
        for t in drawn:                     # planet names only in the "हिन्दी · English" headings
            if re.search(r"\b(Sun|Moon|Mars|Mercury|Jupiter|Venus|Saturn|Rahu|Ketu|Lagna)\b", t):
                self.assertIn(" · ", t, t)
        self.assertLessEqual(sum(t.count("समर्थन") for t in drawn), 8)


class ReleaseFixTests(TestCase):
    """Final release fixes (29 Nov 2026): one strength scale everywhere a planet's strength is printed, the nearer
    window first unless the later one is clearly stronger, and no awkward joiners."""

    FAMOUS = dict(CompositionTests.CHARTS, sonia=("1946-12-09 21:30", 45.7833, 11.5833, "bride"))
    PROFILES = CompositionTests.PROFILES
    _full = ReportSectionsTests._full
    _cache = {}

    def reports(self):
        if not ReleaseFixTests._cache:
            for key in ("sonia", "t25", "t17", "diana", "jobs", "obama", "amitabh", "t33", "t45"):
                ReleaseFixTests._cache[key] = self._full(key)
        return ReleaseFixTests._cache

    def test_printed_strength_matches_the_judgement_layer(self):
        from core.interpret import judge
        from core.pdf import kundali_report as kr
        from core.pdf import i18n
        from core.utils.kundali_yogas import STRENGTH_LABEL, STRENGTH_WORD, strength_word
        from core.utils.life_questions import Reading
        seven = ("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn")
        hi_name = {i18n.planet(p, "hi"): p for p in seven}
        hi_word = {v[1]: k for k, v in STRENGTH_WORD.items()}
        checked = 0
        for key, (life, data, k) in self.reports().items():
            pl = data["planets"]
            r = Reading({n: pl[n]["sign"] for n in kr.ORDER}, {n: pl[n]["lon"] for n in kr.ORDER}, data["asc_sign"])
            texts = [x for t in life["topics"] for x in t["why"]]
            texts += [n for y in data["yogas"] for n in y.get("strength_notes") or []]
            for en, hi in texts:
                for p, word, state in re.findall(r"\b(Sun|Moon|Mars|Mercury|Jupiter|Venus|Saturn): "
                                                 r"(strong|good|average|weakened|weak) \((.)", en):
                    self.assertEqual(word, strength_word(judge.strength_value(r, p)), (key, en))
                    self.assertIn(f"{p}: {word} ({STRENGTH_LABEL[judge.strength_state(r, p)][0]},", en, key)
                    checked += 1
                for name, word in re.findall(r"(\S+): (" + "|".join(hi_word) + r") \(", hi):
                    if name in hi_name:
                        self.assertEqual(hi_word[word], strength_word(judge.strength_value(r, hi_name[name])), (key, hi))
                        checked += 1
            for p in seven:                       # the planet table's dignity column, both languages
                st = judge.strength_state(r, p)
                base = st[:-len("_combust")] if st.endswith("_combust") else st
                for i, lang in ((0, "en"), (1, "hi")):
                    self.assertTrue(kr._dignity(p, pl[p]["sign"], lang, kr._d1_state(data, p))
                                    .startswith(kr.DIGNITY_SHORT[base][i]), (key, p, lang))
        self.assertGreater(checked, 60)
        t25 = self.reports()["t25"][0]
        why = " ".join(x[0] for t in t25["topics"] for x in t["why"])
        self.assertIn("Venus: weakened (in an enemy's sign, Cancer)", why)
        self.assertNotIn("Venus: average (in Cancer)", why)

    def test_nearer_window_first_unless_the_later_is_clearly_stronger(self):
        later_seen = 0
        for key, (life, data, k) in self.reports().items():
            for t in life["topics"]:
                ws = t.get("windows") or []
                if len(ws) < 2:
                    continue
                if ws[0]["start"] > ws[1]["start"]:
                    self.assertTrue(ws[0]["later_stronger"], (key, t["key"], ws))
                    self.assertRegex(t["opening"][0], r"later, in \d{4}|comes later, in \d{4}|the later one",
                                     (key, t["key"]))
                    self.assertRegex(t["opening"][0], r"nearer", (key, t["key"]))
                    later_seen += 1
                else:
                    self.assertFalse(ws[0]["later_stronger"], (key, t["key"]))
        self.assertGreater(later_seen, 0)

    def test_no_awkward_joiners(self):
        for key, (life, data, k) in self.reports().items():
            for t in life["topics"]:
                for x in [t.get("opening", ("", ""))[0]] + [q["para"][0] for q in t["qa"] if q.get("para")]:
                    self.assertNotRegex(x, r"the plain step for your \d+\w\w house", key)
                    self.assertNotRegex(x, r"as your \d+\w\w house( of [^,]+)?, under \w+, shows", key)


class CrashingPageTests(TestCase):
    """Four routes that returned 500 (2026-11-30): each now loads, or is gone on purpose."""

    def setUp(self):
        from core.models import Kundali
        self.owner = User.objects.create_user("own4", "own4@example.com", "pw-12345!")
        self.other = User.objects.create_user("oth4", "oth4@example.com", "pw-12345!")
        self.kundali = Kundali.objects.create(
            user=self.owner, name="Mine", birth_date="1990-01-01 12:00:00", birth_place="Delhi", birth_lat=28.6,
            birth_lon=77.2, birth_timezone="Asia/Kolkata", kundali_type="groom",
            planetary_positions={"Moon": {"sign": "Taurus"}}, divisional_charts={"d1": {}},
            ascendant={"sign_sidereal": "Leo", "degree_in_sign": 10}, dashas=[], houses={}, gunmilan={})

    def test_my_kundali_opens_the_owners_own_kundali(self):
        self.client.force_login(self.owner)
        res = self.client.get(f"/my-kundalis/{self.kundali.id}/", follow=True)
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.redirect_chain, [(f"/kundali/{self.kundali.id}/", 302)])
        self.assertEqual(res.context["kundali"].id, self.kundali.id)

    def test_my_kundali_is_404_for_another_user_or_a_missing_id(self):
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(f"/my-kundalis/{self.kundali.id}/").status_code, 404)
        self.assertEqual(self.client.get(f"/my-kundalis/{self.kundali.id + 999}/").status_code, 404)

    def test_settings_get_and_put(self):
        self.client.force_login(self.owner)
        res = self.client.get("/settings/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["location"]["timezone"], "Asia/Kolkata")
        res = self.client.put("/settings/", {"location": {"lat": 25.3176, "lon": 82.9739, "address": "Varanasi"},
                                             "preferences": {"language": "hi"}}, content_type="application/json")
        self.assertEqual(res.status_code, 200)
        s = res.json()["settings"]
        self.assertEqual((s["location"]["city"], s["location"]["timezone"], s["preferences"]["language"]),
                         ("Varanasi", "Asia/Kolkata", "hi"))

    def test_eclipse_detail_logged_in_uses_the_profile_timezone(self):
        from core.models import Eclipse
        # no dates: Eclipse.save() makes datetimes aware, which the database refuses while USE_TZ is False
        e = Eclipse.objects.create(eclipse_type="lunar", magnitude=1.18)
        profile = self.owner.profile       # login re-saves this cached profile (post_save signal), so set it here
        profile.timezone, profile.city = "America/New_York", "New York"
        profile.save()
        self.client.force_login(self.owner)
        res = self.client.get(f"/eclipses/{e.id}/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["user_location"]["timezone"], "America/New_York")
        self.assertEqual(res.json()["user_location"]["city"], "New York")

    def test_yoga_stats_page_is_removed(self):
        # a developer page of raw database counts with no template, no links and no sitemap entry: removed
        self.assertEqual(self.client.get("/auspicious-yogas/stats/").status_code, 404)


class CityRuleTests(TestCase):
    """One city rule (utils/user_city.py): picked now > the user's saved city > the visitor's last choice > Varanasi.
    The heading and the location box always show the same city."""

    def _box(self, res):
        m = re.search(r'name="city" value="([^"]*)"', res.content.decode())
        return m.group(1) if m else None

    def test_varanasi_by_default_everywhere(self):
        res = self.client.get("/panchang/")
        self.assertEqual(self._box(res), "Varanasi")
        self.assertContains(res, "• Varanasi</p>")
        res = self.client.get("/aaj-ka-choghadiya/")
        self.assertContains(res, "<h1>Aaj Ka Choghadiya Varanasi ·")
        self.assertEqual(self._box(res), "Varanasi")
        res = self.client.get("/festivals/")
        self.assertEqual(self._box(res), "Varanasi")
        self.assertContains(res, "times in the list are for <strong>Varanasi</strong>")
        self.assertEqual(self._box(self.client.get("/aaj-ka-panchang/")), "Varanasi")

    def test_a_picked_city_is_remembered_on_the_next_pages(self):
        self.assertEqual(self._box(self.client.get("/shubh-muhurat/?city=Mumbai")), "Mumbai")
        res = self.client.get("/aaj-ka-choghadiya/")
        self.assertContains(res, "<h1>Aaj Ka Choghadiya Mumbai ·")
        self.assertEqual(self._box(res), "Mumbai")
        res = self.client.get("/panchang/")
        self.assertEqual(self._box(res), "Mumbai")
        self.assertContains(res, "• Mumbai</p>")
        res = self.client.get("/aaj-ka-panchang/")
        self.assertContains(res, "<h1>Aaj Ka Panchang Mumbai ·")
        self.assertEqual(self._box(res), "Mumbai")
        self.assertEqual(self._box(self.client.get("/festivals/")), "Mumbai")

    def test_the_signed_in_users_saved_city_comes_before_the_last_choice(self):
        u = User.objects.create_user("cityrule", "cityrule@example.com", "pw-12345!")
        p = u.profile          # login re-saves this cached profile, so set it here
        p.city, p.latitude, p.longitude, p.timezone = "Pune", 18.5204, 73.8567, "Asia/Kolkata"
        p.save()
        self.client.get("/shubh-muhurat/?city=Mumbai")              # chosen before signing in
        self.client.force_login(u)
        res = self.client.get("/panchang/")
        self.assertEqual(self._box(res), "Pune")
        self.assertContains(res, "• Pune</p>")
        self.assertEqual(self._box(self.client.get("/panchang-finder/")), "Pune")


class SamplePdfAndGocharTeaserTests(TestCase):
    """The free sample kundali report is linked on Create Kundali and the home page, in the page's language, and
    the login page in front of /transits/ shows the transit wheel, not the kundali teaser."""

    def test_sample_pdf_files_exist(self):
        from django.conf import settings
        for name in ("kundali-report-sample.pdf", "kundali-report-sample-hi.pdf"):
            path = settings.BASE_DIR / "static" / "samples" / name
            self.assertTrue(path.exists(), name)
            self.assertEqual(path.read_bytes()[:5], b"%PDF-")

    def test_create_kundali_and_home_link_the_sample(self):
        for url in ("/kundali/create", "/"):
            res = self.client.get(url)
            self.assertContains(res, 'class="sample-pdf"')
            self.assertContains(res, "samples/kundali-report-sample.pdf")
        hi = self.client.get("/hi/kundali/create")
        self.assertContains(hi, "नमूना PDF खोलें")

    def test_gochar_login_shows_the_transit_wheel(self):
        res = self.client.get("/accounts/login/?next=/transits/")
        self.assertContains(res, "kt-wheel")
        self.assertContains(res, "landing/transit.webp")
        self.assertNotContains(res, "kt-head")
        res = self.client.get("/accounts/login/?next=/kundali/create")
        self.assertContains(res, "kt-head")
        self.assertNotContains(res, "kt-wheel")
        self.assertContains(self.client.get("/register/?next=/transits/"), "kt-wheel")


class FreeKundaliPageTests(TestCase):
    """The free kundali page shows the chart and a taste of each chapter in the report's look; the full readings
    are locked (not sent at all). A buyer of that kundali's report sees everything on the page."""

    def setUp(self):
        self.user = User.objects.create_user("free1", "f@example.com", "x-pass-12345")
        self.k = _kundali(self.user)
        self.client.force_login(self.user)

    def _chart_json(self, html):
        import json
        m = re.search(r'id="chart-json"[^>]*>(.*?)</script>', html, re.S)
        return json.loads(m.group(1))

    def test_free_page_locks_the_report_chapters(self):
        res = self.client.get(f"/kundali/{self.k.id}/")
        html = res.content.decode()
        self.assertFalse(res.context["unlocked"])
        self.assertContains(res, "Janma Kundali")
        self.assertContains(res, 'class="kd-lock-card"')
        self.assertContains(res, "Unlock in the full report · ₹500")
        self.assertContains(res, "samples/kundali-report-sample.pdf")
        for hidden in ("mahadasha-card", "Strength of the planets", "Divisional chart check", "Technical details"):
            self.assertNotIn(hidden, html.split('<div class="container kd">', 1)[1])
        self.assertEqual(list(self._chart_json(html)["divisional_charts"]), ["d1"])   # vargas not in the page data
        self.assertEqual(len(res.context["planet_rows"]), 9)
        self.assertLessEqual(len(res.context["chart_yogas"]["answers"]), 2)
        self.assertIn("md", res.context["dasha_now"])
        hi = self.client.get(f"/hi/kundali/{self.k.id}/")
        self.assertContains(hi, "पूरी रिपोर्ट में खोलें")

    def test_buyer_sees_everything(self):
        from core.models import Purchase
        Purchase.objects.create(product="kundali_pdf", user=self.user, kundali=self.k, currency="INR", amount=50000,
                                gateway="razorpay", status="paid", buyer_name="F", buyer_email="f@example.com")
        res = self.client.get(f"/kundali/{self.k.id}/")
        html = res.content.decode()
        self.assertTrue(res.context["unlocked"])
        self.assertContains(res, "mahadasha-card")
        self.assertContains(res, "Download your PDF")
        self.assertNotContains(res, 'class="kd-lock-card"')
        self.assertIn("d9", self._chart_json(html)["divisional_charts"])

    def test_top10_preview_sends_only_the_free_answers(self):
        from core.view_kundali import FREE_TOP10, chart_yogas_doshas, get_structured_dashas, _running_periods
        full = chart_yogas_doshas(self.k, _running_periods(get_structured_dashas(self.k)))["top10"]
        res = self.client.get(f"/kundali/{self.k.id}/")
        html = res.content.decode().split('<div class="container kd">', 1)[1]
        top = res.context["chart_yogas"]["top10"]
        self.assertEqual([x["q"] for x in top], [x["q"] for x in full])
        shown = [x for x in top if x["a"]]
        self.assertLessEqual(len(shown), FREE_TOP10)
        self.assertContains(res, "Your answer is in the report")
        for x, f in zip(top, full):
            if not x["a"] and f["a"][0] not in " ".join(y["a"][0] for y in shown):
                self.assertNotIn(f["a"][0], html)            # a locked answer is not in the page at all

    def test_locked_questions_show_a_verdict_without_timing(self):
        res = self.client.get(f"/kundali/{self.k.id}/")
        locked = res.context["chart_yogas"]["locked_questions"]
        self.assertTrue(locked)
        for q in locked:
            self.assertTrue(q["title"])
            if q["hook"]:
                self.assertFalse(any(c.isdigit() for c in q["hook"][0] + q["hook"][1]))
        self.assertTrue(any(q["verdict_label"] for q in locked))
        self.assertContains(res, "When, why and the remedy: in the report")

    def test_sample_pages_link_into_the_sample_pdf(self):
        res = self.client.get(f"/kundali/{self.k.id}/")
        self.assertContains(res, "samples/pages/en-top10.webp")
        self.assertContains(res, "kundali-report-sample.pdf#page=3")
        hi = self.client.get(f"/hi/kundali/{self.k.id}/")
        self.assertContains(hi, "samples/pages/hi-top10.webp")
        self.assertContains(hi, "kundali-report-sample-hi.pdf#page=3")

    def test_planet_table_has_lagna_and_pada(self):
        from core.view_kundali import _pada
        self.assertEqual(_pada(118.697), 4)          # Ashlesha 4
        self.assertEqual(_pada(316.22), 3)           # Shatabhisha 3
        self.assertEqual(_pada(0.1), 1)
        self.assertIsNone(_pada(None))
        res = self.client.get(f"/kundali/{self.k.id}/")
        self.assertEqual(res.context["lagna_row"]["house"], 1)
        self.assertTrue(all(1 <= r["pada"] <= 4 for r in res.context["planet_rows"]))
        self.assertContains(res, 'id="posRows"')
        self.assertNotContains(res, 'id="planetDetails"')

    def test_age_span_never_repeats_one_age(self):
        from core.utils.life_questions import _age_span
        self.assertEqual(_age_span(35, 35), "35")
        self.assertEqual(_age_span(35, 37), "35-37")

    def test_buyer_sees_all_top10_answers(self):
        from core.models import Purchase
        Purchase.objects.create(product="kundali_pdf", user=self.user, kundali=self.k, currency="INR", amount=50000,
                                gateway="razorpay", status="paid", buyer_name="F", buyer_email="f@example.com")
        res = self.client.get(f"/kundali/{self.k.id}/")
        self.assertTrue(all(x["a"] for x in res.context["chart_yogas"]["top10"]))
        self.assertNotContains(res, "Your answer is in the report")
        self.assertNotContains(res, "Look inside the report")


class WindowReadabilityTests(TestCase):
    """Owner review 1 Dec 2026: the dated windows must read as useful advice: no best window of a few months, the
    children window not a copy of the marriage window, the job-change window not a copy of the career step, no date
    range printed twice in the Top 10, and a first-marriage window in the usual age band when the chart has one.
    Made-up birth data only."""
    NATIVES = [("1998-03-11 06:40", 25.3176, 82.9739, "groom"), ("1991-07-02 21:15", 28.6139, 77.2090, "bride"),
               ("1988-08-21 12:59", 26.8467, 80.9462, "groom"), ("2004-08-25 03:30", 19.0760, 72.8777, "bride"),
               ("1996-12-19 04:29", 22.5726, 88.3639, "groom"), ("2002-01-30 15:05", 12.9716, 77.5946, "bride")]

    def _life(self, when, lat, lon, kind, **profile):
        import pytz
        from core.kundali_calculator import KundaliCalculator
        from core.models import Kundali
        from core.pdf import kundali_report as kr
        from core.view_kundali import save_dashas_to_database
        tz = pytz.timezone("Asia/Kolkata")
        dt = tz.localize(datetime.strptime(when, "%Y-%m-%d %H:%M"))
        d = KundaliCalculator(dt, lat, lon, 5.5).calculate_all_data()
        k = Kundali.objects.create(name="W", birth_date=dt.replace(tzinfo=None), birth_place="X", birth_lat=lat,
                                   birth_lon=lon, birth_timezone="Asia/Kolkata", kundali_type=kind,
                                   planetary_positions=d["d1_chart"], divisional_charts=d["divisional_charts"],
                                   houses=d["houses"], ascendant=d["ascendant"], dashas=d["structured_dashas"],
                                   **profile)
        save_dashas_to_database(k, d["structured_dashas"])
        now = tz.localize(datetime(2026, 12, 1, 12))
        return kr.life_answers(k, kr.collect(k, now), now), dt.replace(tzinfo=None)

    def test_windows_read_well(self):
        from collections import Counter
        from core.utils.life_questions import MIN_WINDOW_MONTHS
        span = re.compile(r"[A-Z][a-z]{2} \d{4} to [A-Z][a-z]{2} \d{4}")
        short = total = 0
        for native in self.NATIVES:
            life, birth = self._life(*native)
            t = {x["key"]: x for x in life["topics"]}
            for x in life["topics"]:
                if x.get("windows"):
                    total += 1
                    w = x["windows"][0]
                    short += (datetime.fromisoformat(str(w["end"])[:19]) -
                              datetime.fromisoformat(str(w["start"])[:19])).days < 30.44 * MIN_WINDOW_MONTHS
            m, c = t["marriage"].get("windows") or [], t["children"].get("windows") or []
            if m and c:
                self.assertNotEqual((str(m[0]["start"])[:7], str(m[0]["end"])[:7]),
                                    (str(c[0]["start"])[:7], str(c[0]["end"])[:7]), native)
            jq = next(q for q in t["career"]["qa"] if q.get("qid") == "career.jobs")
            jobs, step = jq["facts"].get("windows") or [], t["career"].get("windows") or []
            if jobs and step and jq["state"] != "same":       # "same" says so in words (decisions 79)
                self.assertNotEqual((str(jobs[0]["start"])[:7], str(jobs[0]["end"])[:7]),
                                    (str(step[0]["start"])[:7], str(step[0]["end"])[:7]), native)
            seen = Counter(s for item in life["sections"]["top10"] for s in set(span.findall(item["a"][0])))
            self.assertLessEqual(max(seen.values(), default=0), 1, native)
        self.assertLessEqual(short, total * 0.1)           # was about 11%; now a few, where nothing longer exists

    def test_age_rule_for_a_first_marriage(self):
        from core.utils.life_questions import MARRIAGE_USUAL_UNTIL
        life, birth = self._life("2004-08-25 03:30", 19.0760, 72.8777, "bride")    # 22 on the report date
        m = next(x for x in life["topics"] if x["key"] == "marriage")
        self.assertTrue(m["branch"].startswith("first_marriage"))
        age = (datetime.fromisoformat(str(m["windows"][0]["start"])[:19]) - birth).days / 365.25
        self.assertLessEqual(age, MARRIAGE_USUAL_UNTIL)

    def test_at_45_single_or_divorced(self):
        span = re.compile(r"[A-Z][a-z]{2} \d{4} to [A-Z][a-z]{2} \d{4}")
        for profile, m_branch, c_branch in (({"marital_status": "single", "has_children": "no"}, "first_marriage_single", "family"),
                                            ({"marital_status": "divorced", "has_children": "yes"}, "companionship", "welfare"),
                                            ({"marital_status": "divorced", "has_children": "no"}, "companionship", "family")):
            life, _ = self._life("1981-06-30 21:40", 18.5204, 73.8567, "bride", **profile)
            t = {x["key"]: x for x in life["topics"]}
            self.assertEqual((t["marriage"]["branch"], t["children"]["branch"]), (m_branch, c_branch))
            self.assertFalse(any(q["q"][0].startswith("Early, timely") for q in t["marriage"]["qa"]))
            if c_branch == "family":                       # said no children: never "your children"
                text = " ".join((q.get("para") or q["a"])[0] for q in t["children"]["qa"])
                self.assertNotIn("your children", text)
            body = " ".join((q.get("para") or q["a"])[0] for x in life["topics"] for q in x["qa"])
            for item in life["sections"]["top10"]:         # the Top 10 never prints dates the full answer lacks
                for d in span.findall(item["a"][0]):
                    self.assertIn(d, body, (profile, item["q"][0]))


class LifeDetailsFormAndReadingTests(TestCase):
    """Owner review 1 Dec 2026: detailed marital status, work and where the customer lives; up to three concerns
    and one question that lead the reading. Not yet married hides (and stores "no" for) the children question.
    Made-up birth data only."""

    def _post(self, **extra):
        data = {"name": "Form Test", "birth_date": "1998-03-11", "birth_time": "06:40", "lat": "25.3176",
                "lon": "82.9739", "timezone": "Asia/Kolkata", "kundali_type": "groom", **extra}
        self.assertEqual(self.client.post("/kundali/generate", data).status_code, 302)
        from core.models import Kundali
        return Kundali.objects.order_by("-id").first()

    def test_form_shows_the_new_fields(self):
        page = self.client.get("/kundali/create").content.decode()
        for needle in ('name="residence"', 'name="concerns"', 'name="question"', 'value="arranging"',
                       'value="exam_prep"', 'value="farming"', 'id="pfChildrenRow"'):
            self.assertIn(needle, page)

    def test_not_married_stores_no_children_and_concerns_are_capped(self):
        k = self._post(marital_status="single", has_children="yes", occupation="exam_prep", residence="village",
                       concerns=["govt_job", "marriage", "money", "health"], question="  Meri sarkari \t naukri kab lagegi? ")
        self.assertEqual(k.has_children, "no")
        self.assertEqual(k.concern_list(), ["govt_job", "marriage", "money"])
        self.assertEqual(k.question, "Meri sarkari naukri kab lagegi?")
        k2 = self._post(marital_status="married", has_children="yes", concerns=["nonsense"])
        self.assertEqual((k2.has_children, k2.concerns), ("yes", ""))

    def test_question_matching(self):
        from core.interpret.concerns import match
        cases = {"When will I get married?": "marriage", "Meri shaadi kab hogi?": "marriage",
                 "मेरी सरकारी नौकरी कब लगेगी?": "govt_job", "Will I settle in Canada?": "abroad",
                 "Is my husband supportive?": "married_life", "Zameen kab milegi?": "property",
                 "When will my financial problems end?": "money", "Kya court case jeetunga?": "disputes",
                 "What is my purpose in life?": None}
        for q, want in cases.items():
            self.assertEqual(match(q), want, q)

    def test_branches_for_the_new_situations(self):
        from core.interpret.stages import branch
        self.assertEqual(branch("marriage", 27, {"marital_status": "arranging"}), "arranging")
        self.assertEqual(branch("marriage", 29, {"marital_status": "engaged"}), "engaged")
        self.assertEqual(branch("marriage", 42, {"marital_status": "separated"}), "separated")
        self.assertEqual(branch("marriage", 40, {"marital_status": "remarried"}), "harmony")
        self.assertEqual(branch("marriage", 67, {"marital_status": "widowed"}), "family_harmony")
        self.assertEqual(branch("marriage", 16, {}), "first_marriage")
        self.assertEqual(branch("children", 26, {"marital_status": "single", "has_children": "no"}), "after_marriage")
        self.assertEqual(branch("children", 38, {"marital_status": "divorced", "has_children": "no"}),
                         "after_remarriage")
        self.assertEqual(branch("children", 44, {"marital_status": "married", "has_children": "no"}), "family")
        self.assertEqual(branch("career", 24, {"occupation": "exam_prep"}), "exam_prep")
        self.assertEqual(branch("career", 45, {"occupation": "farming"}), "farming")
        self.assertEqual(branch("business", 45, {"occupation": "business"}), "owner")
        self.assertEqual(branch("foreign", 40, {"residence": "abroad"}), "abroad")
        self.assertEqual(branch("education", 27, {"occupation": "private_job"}), "learning")

    def test_reading_follows_the_profile_concerns_and_question(self):
        import pytz
        from core.pdf import kundali_report as kr
        k = self._post(marital_status="arranging", occupation="exam_prep", residence="abroad",
                       concerns=["govt_job", "marriage"], question="मेरी सरकारी नौकरी कब लगेगी?")
        now = pytz.timezone("Asia/Kolkata").localize(datetime(2026, 12, 1, 12))
        life = kr.life_answers(k, kr.collect(k, now), now)
        t = {x["key"]: x for x in life["topics"]}
        qs = [q["q"][0] for x in life["topics"] for q in x["qa"]]
        self.assertEqual(t["marriage"]["branch"], "arranging")
        self.assertFalse(any(q.startswith(("Love or arranged", "When might a job change", "Work abroad?",
                                           "Is foreign travel indicated?")) for q in qs))
        self.assertTrue(any(q.startswith("After marriage, when") for q in qs))
        top = life["sections"]["top10"]
        self.assertTrue(top[0]["qid"].startswith(("career.", "rivals.")))     # the first concern leads
        yq = life["sections"]["question"]
        self.assertEqual(yq["concern"], "govt_job")
        self.assertTrue(yq["answers"])
        pdf = kr.build(k, lang="en", licensee="T", email="t@example.com", order_ref="T", now=now)
        self.assertGreater(len(pdf), 50000)
        page = self.client.get(f"/kundali/{k.id}/").content.decode()
        self.assertIn("मेरी सरकारी नौकरी कब लगेगी?", page)
        self.assertIn("Answered from your chart on the first page of your report.", page)

    def test_disputes_are_answered_as_a_case_never_as_a_promise(self):
        import pytz
        from core.interpret.concerns import dispute_kind
        from core.pdf import kundali_report as kr
        self.assertEqual(dispute_kind("Zameen ka case kab khatam hoga?"), "property")
        self.assertEqual(dispute_kind("Divorce case and maintenance kab tak?"), "family")
        self.assertIn('name="dispute_type"', self.client.get("/kundali/create").content.decode())
        k = self._post(marital_status="married", occupation="farming", residence="village",
                       question="Zameen ka case kab khatam hoga?")
        self.assertEqual(k.dispute_type, "property")                 # inferred from the question
        k2 = self._post(concerns=["disputes"])
        self.assertEqual(k2.dispute_type, "other")                   # ticked without a kind
        now = pytz.timezone("Asia/Kolkata").localize(datetime(2026, 12, 1, 12))
        life = kr.life_answers(k, kr.collect(k, now), now)
        rivals = next(t for t in life["topics"] if t["key"] == "rivals")
        qids = [q.get("qid") for q in rivals["qa"]]
        self.assertEqual(qids[:3], ["rivals.case_when", "rivals.settle", "rivals.case_area.property"])
        text = " ".join(q["para"][0] for q in rivals["qa"][:3])
        self.assertIn("lawyer", text)
        self.assertNotRegex(text, r"(?i)you will win|will win (the|your) case|certain to win")
        self.assertEqual(life["sections"]["question"]["concern"], "disputes")
        self.assertTrue(any("court will decide" in c[0] for c in rivals["caveats"]))
        # "kab khatam hoga?" asks when it ends: the timing answer speaks of a close, still without a verdict
        from core.interpret.concerns import asks_close
        self.assertTrue(asks_close("केस का फैसला कब आएगा?") and asks_close("When will my divorce case end?")
                        and asks_close("मेरा कोर्ट केस कब सुलझेगा?") and asks_close("Case kab suljhega"))
        self.assertFalse(asks_close("Will I win the property case?") or asks_close("Is the land mine?"))
        self.assertTrue(k.profile().get("dispute_close"))
        self.assertEqual(rivals["qa"][0]["q"][0], "When can the dispute be brought to a close?")
        self.assertIn("close", rivals["qa"][0]["para"][0])
        self.assertIn("no chart can foretell", rivals["qa"][0]["para"][0])
        k3 = self._post(concerns=["disputes"], question="Will I win the property case?")
        self.assertNotIn("dispute_close", k3.profile())
        # the typed question's answers lead the Top 10 even when another ticked concern shares their dates
        import pytz as _tz
        live = self._post(birth_date="1982-03-21", birth_time="07:45", marital_status="married", has_children="yes",
                          occupation="private_job", residence="metro", concerns=["career", "disputes"],
                          dispute_type="property", question="केस का फैसला कब आएगा?")
        n2 = _tz.timezone("Asia/Kolkata").localize(datetime(2026, 12, 1, 21))
        life2 = kr.life_answers(live, kr.collect(live, n2), n2)
        top = life2["sections"]["top10"]                       # the PDF's; the page uses the same call
        self.assertEqual(top[0]["qid"], "rivals.case_when")
        self.assertEqual(top[0]["q"][0], "When can the dispute be brought to a close?")


class IndexWindowTests(TestCase):
    """Year pages outside the indexed window say noindex; past festival pages point to the next date (utils/seo_years.py)."""

    def setUp(self):
        from unittest import mock
        from core.views import seo_views
        p1 = mock.patch("core.utils.seo_years.this_year", return_value=2026)
        p2 = mock.patch.object(seo_views, "_today", return_value=date(2026, 12, 3))
        p1.start(); p2.start()
        self.addCleanup(p1.stop); self.addCleanup(p2.stop)

    def test_window(self):
        from core.utils.seo_years import indexable
        self.assertEqual([indexable(y, 2026) for y in (2023, 2024, 2036, 2037)], [False, True, True, False])

    def test_robots_meta(self):
        self.assertContains(self.client.get("/festivals/2017/holi/"), 'content="noindex, follow"')
        self.assertContains(self.client.get("/festivals/2060/diwali/"), 'content="noindex, follow"')
        self.assertNotContains(self.client.get("/festivals/2027/holi/"), "noindex")
        self.assertContains(self.client.get("/festivals/2017/"), 'content="noindex, follow"')
        self.assertContains(self.client.get("/shubh-muhurat/vivah/2050/"), 'content="noindex, follow"')

    def test_past_page_points_to_next_date(self):
        res = self.client.get("/festivals/2024/dhanteras/")
        self.assertEqual(res.context["upcoming"][0], 2027)
        self.assertContains(res, 'href="/festivals/2027/dhanteras/"')
        self.assertEqual(res.context["other_years"][0][0], 2027)
        hi = self.client.get("/hi/festivals/2024/dhanteras/").content.decode()
        self.assertIn("की अगली तिथि", hi)
        # an upcoming festival gets no banner, and no link out of the window
        res = self.client.get("/festivals/2027/holi/")
        self.assertIsNone(res.context["upcoming"])
        self.assertTrue(all(y <= 2036 for y, _ in res.context["other_years"]))


class GocharYearTests(TestCase):
    """Rashifal 2027, the gochar pages and the Sade Sati checker (core/utils/gochar_year.py), owner's request 8 Dec 2026.
    The dates are checked against what independent panchangs published (PanchangBodh, Astroyogi, Jagannatha Hora,
    Drik Panchang), and the Sade Sati picture against published 2027 Sade Sati tables."""

    def test_2027_transit_dates_match_published_panchangs(self):
        from core.utils import gochar_year as gy
        days = lambda p, y: [(e["kind"], e["at"].date().isoformat()) for e in gy.events(p, y)]
        self.assertIn(("ingress", "2026-12-05"), days("Rahu", 2026))          # mean node, 22:32 IST
        rahu = gy.events("Rahu", 2026)[-1]["at"]
        self.assertEqual((rahu.hour, rahu.minute // 10), (22, 3))
        self.assertEqual([d for k, d in days("Jupiter", 2027) if k == "ingress"], ["2027-01-25", "2027-06-26", "2027-11-26"])
        sat = days("Saturn", 2027)
        self.assertEqual([d for k, d in sat if k == "ingress"], ["2027-06-03", "2027-10-20"])
        self.assertIn(("retro", "2027-08-09"), sat)
        self.assertIn(("direct", "2027-12-24"), sat)
        self.assertEqual(gy.stays("Rahu", 2027)[0]["end"].date().isoformat(), "2028-06-24")
        self.assertEqual(gy.stays("Saturn", 2027)[-1]["end"].date().isoformat(), "2028-02-23")

    def test_sade_sati_2027_matches_published_tables(self):
        from core.utils import gochar_year as gy
        g = gy.gochar("shani", 2027)          # stays: Pisces (to 3 Jun), Aries (to 20 Oct), Pisces
        sade = {r["slug"]: r["sade"] for r in g["rashis"]}
        self.assertEqual(sade["mesh"], ["sade", "sade", "sade"])              # rising, peak, rising
        self.assertEqual(sade["vrishabh"], [None, "sade", None])              # begins 3 Jun, pauses 20 Oct
        self.assertEqual(sade["kumbh"], ["sade", None, "sade"])               # a break 3 Jun to 20 Oct
        self.assertEqual(sade["meen"], ["sade", "sade", "sade"])
        self.assertEqual(sade["simha"], ["ashtama", None, "ashtama"])
        self.assertEqual(sade["dhanu"], ["kantak", None, "kantak"])
        self.assertEqual(sade["makar"], [None, "kantak", None])
        self.assertEqual(sade["kanya"], [None, "ashtama", None])
        self.assertEqual(sade["tula"], [])

    def test_every_reading_is_complete_bilingual_and_never_frightening(self):
        import re
        from core.utils import gochar_year as gy
        fear = re.compile(r"\b(death|die|dies|accident|disaster|ruin|curse|danger)\b|मृत्यु|मौत|दुर्घटना|विनाश|श्राप", re.I)
        # owner, 8 Dec 2026: nothing that urges conflict with other people
        fight = re.compile(r"\b(enem(y|ies)|defeat|destroy|crush|revenge|rivals?|victory|win over)\b|शत्रु|दुश्मन|"
                           r"(?<![\u0900-\u097f])(विरोधी|विजय|बदला|हराना)(?![\u0900-\u097f])", re.I)
        for year in (2026, 2027, 2028):
            for r in gy.all_readings(year):
                texts = list(r["overview"]) + [r["sade_line"]] + r["remedies"]
                texts += [l for s in r["sections"] for row in s["rows"] for l in row["lines"]]
                texts += [a["text"] for a in r["areas"]] + [a["reason"] for a in r["areas"] if a["reason"]]
                texts += [l for m in r["months"] for l in m["lines"]]
                texts += [p for a in r["life"] for p in a["paras"]] + [r["karma"]["intro"]] + r["karma"]["actions"]
                for en, hi in texts:
                    self.assertTrue(en.strip() and hi.strip(), (year, r["slug"]))
                    self.assertRegex(hi, "[\u0900-\u097f]")
                    self.assertNotRegex(hi, "[A-Za-z]{3,}", (year, r["slug"], hi))
                    self.assertFalse(fear.search(en) or fear.search(hi), (year, r["slug"], en))
                    self.assertFalse(fight.search(en) or fight.search(hi), (year, r["slug"], en))
                self.assertEqual(len(r["months"]), 12)
                self.assertTrue(all(2 <= m["stars"] <= 5 for m in r["months"]))
                # the overview's "biggest support" and "main thing to manage" agree with the graha rows
                for s in r["sections"]:
                    for row in s["rows"]:
                        self.assertEqual(row["good"], row["house"] in gy.GOOD[s["planet"]])
                # the area level agrees with its reason
                for a in r["areas"]:
                    if a["reason"] and a["level"] == "care":
                        self.assertTrue(a["reason"][0].startswith("The main load"))
                    if a["reason"] and a["level"] == "good":
                        self.assertTrue(a["reason"][0].startswith("Most support"))

    def test_sade_sati_line_agrees_with_the_lifetime_calculation(self):
        from datetime import date
        from core.utils import gochar_year as gy
        for rashi in range(12):
            r = gy.year_reading(rashi, 2027)
            periods = gy.sade_sati_periods(rashi)
            in_2027 = [p for p in periods if p["start"] <= date(2027, 12, 31) and p["end"] >= date(2027, 1, 1)]
            self.assertEqual(bool(in_2027), not r["sade_line"][0].startswith("There is no"), r["slug"])

    def test_pages_and_checker(self):
        for url in ("/rashifal/2027/", "/rashifal/2027/mesh/", "/hi/rashifal/2027/meen/", "/gochar/",
                    "/gochar/shani/2027/", "/gochar/guru/2027/", "/hi/gochar/rahu-ketu/2027/", "/sade-sati/"):
            self.assertEqual(self.client.get(url).status_code, 200, url)
        for url in ("/rashifal/2040/", "/rashifal/2027/abc/", "/gochar/mars/2027/"):
            self.assertEqual(self.client.get(url).status_code, 404, url)
        self.assertEqual(self.client.get("/rashifal/mesh/").status_code, 200)       # the daily page still resolves
        res = self.client.get("/sade-sati/?rashi=vrishabh")
        self.assertContains(res, "noindex")
        self.assertEqual(res.context["moon"]["slug"], "vrishabh")
        # 15 May 1990, 06:00 IST: Moon at 267.6 deg sidereal, Dhanu (checked by hand: full moon was 9 May 1990)
        res = self.client.get("/sade-sati/?dob=1990-05-15&tob=06:00")
        self.assertEqual(res.context["moon"]["slug"], "dhanu")
        self.assertTrue(res.context["periods"][0]["start_age"] >= 0)
        self.assertContains(self.client.get("/sade-sati/?dob=bad"), "valid birth date")
        self.assertIn("/sade-sati/?", self.client.get("/robots.txt").content.decode())
        sm = self.client.get("/sitemap-gochar.xml").content.decode()
        self.assertIn("/rashifal/2027/kumbh/", sm)
        self.assertIn("/gochar/rahu-ketu/2027/", sm)

    def test_eight_life_areas_karma_and_length(self):
        import re
        from core.utils import gochar_year as gy
        for rashi in range(12):
            r = gy.year_reading(rashi, 2027)
            self.assertEqual([a["key"] for a in r["life"]],
                             ["career", "money", "love", "marriage", "education", "property", "travel", "health"])
            for a in r["life"]:
                self.assertIn(a["level"], ("good", "mixed", "care"))
                self.assertGreaterEqual(len(a["paras"]), 4)            # level, houses/aspects, months, what to do
            self.assertIn(r["karma"]["planet"], gy.SLOW)
            self.assertEqual(len(r["karma"]["actions"]), 3)
        mesh = gy.year_reading(0, 2027)
        self.assertEqual(mesh["karma"]["planet"], "Saturn")          # Sade Sati year: Shani needs the most help
        # the page is a full reading (owner: at least 1800-2000 words)
        html = self.client.get("/rashifal/2027/mesh/").content.decode()
        body = html[html.index('<div class="pg rf gy">'):html.index("site-footer") if "site-footer" in html else None]
        body = re.sub(r"(?s)<(script|style).*?</\1>", " ", body)
        words = len(re.sub(r"<[^>]+>", " ", body).split())
        self.assertGreaterEqual(words, 1800, words)
        self.assertContains(self.client.get("/rashifal/2027/mesh/"), "Navneet Mishra")
        self.assertContains(self.client.get("/hi/rashifal/2027/mesh/"), "नवनीत मिश्रा")

    def test_method_page_shows_the_rules_the_code_uses(self):
        from core.utils import rashifal as rf
        res = self.client.get("/rashifal/method/")
        self.assertEqual(res.status_code, 200)
        jup = next(r for r in res.context["rows"] if r["name"][0].startswith("Guru"))
        self.assertEqual(jup["good"], ", ".join(str(h) for h in sorted(rf.GOOD["Jupiter"])))
        self.assertIn("5–4", jup["vedha"])
        self.assertContains(res, "Phaladeepika")
        self.assertContains(res, "Navneet Mishra")
        self.assertEqual(self.client.get("/hi/rashifal/method/").status_code, 200)
        self.assertContains(self.client.get("/rashifal/mesh/"), "Navneet Mishra")      # the daily page carries it too


class SamvatTests(TestCase):
    """Vikram Samvat and Shaka turn over on Chaitra Shukla Pratipada; ghati-pal from seconds."""

    def test_era_years_turn_over_on_hindu_new_year(self):
        from datetime import date, timedelta
        from core.utils import samvat
        ny = samvat.new_year(2027)
        self.assertIsNotNone(ny)
        self.assertEqual(samvat.era_years(ny - timedelta(days=1)), {"vikram": 2083, "shaka": 1948, "kali": 5127})
        self.assertEqual(samvat.era_years(ny), {"vikram": 2084, "shaka": 1949, "kali": 5128})
        self.assertEqual(samvat.era_years(date(2026, 12, 17)), {"vikram": 2083, "shaka": 1948, "kali": 5127})

    def test_ghati_pal(self):
        from core.utils import samvat
        self.assertEqual(samvat.ghati_pal(24 * 60), (1, 0, 0))
        self.assertEqual(samvat.ghati_pal(12 * 3600), (30, 0, 0))
        self.assertEqual(samvat.ghati_pal(24 * 60 + 24 + 2), (1, 1, 5))


class AajGyaanTests(TestCase):
    """Today's tithi and nakshatra explained on Aaj ka panchang."""

    def test_tithi_and_nakshatra(self):
        from core.utils import aaj_gyaan
        g = aaj_gyaan.today("Shukla Paksha Ashtami", "Purva Bhadrapada")
        self.assertEqual(g["tithi"]["deity"][0], "Shiva")
        self.assertEqual(g["tithi"]["group"][0], "Jaya (victory)")
        self.assertEqual(g["nakshatra"]["number"], 25)
        self.assertEqual(g["nakshatra"]["lord"][0], "Jupiter")
        self.assertEqual(g["nakshatra"]["deity"][1], "अजैकपाद")

    def test_amavasya_and_purnima_are_purna(self):
        from core.utils import aaj_gyaan
        self.assertEqual(aaj_gyaan.today("Krishna Paksha Amavasya", None)["tithi"]["deity"][0], "the Pitris (ancestors)")
        self.assertEqual(aaj_gyaan.today("Shukla Paksha Purnima", None)["tithi"]["group"][0], "Purna (full)")


class KashiFestivalRuleTests(TestCase):
    """Rules corrected after comparing with the BHU, Thakur Prasad and Hrishikesh panchangs (December 2026)."""

    def _date(self, year, slug):
        return next(f["date"] for f in fc.compute_festivals(year) if f["slug"] == slug)

    def test_rules_match_the_kashi_panchangs(self):
        self.assertEqual(self._date(2027, "akshaya-tritiya"), date(2027, 5, 9))         # Thakur Prasad
        self.assertEqual(self._date(2026, "akshaya-tritiya"), date(2026, 4, 20))        # Hrishikesh
        self.assertEqual(self._date(2023, "narak-chaturdashi"), date(2023, 11, 11))     # BHU
        self.assertEqual(self._date(2027, "narak-chaturdashi"), date(2027, 10, 27))     # Thakur Prasad
        self.assertEqual(self._date(2023, "chhath-puja-sandhya-arghya"), date(2023, 11, 19))
        self.assertEqual(self._date(2025, "chhath-puja-sandhya-arghya"), date(2025, 10, 27))
        self.assertEqual(self._date(2025, "karwa-chauth"), date(2025, 10, 10))
        self.assertEqual(self._date(2027, "sharad-purnima"), date(2027, 10, 14))
        self.assertEqual(self._date(2026, "maha-navami"), date(2026, 10, 19))            # Hrishikesh: with Ashtami
        self.assertEqual(self._date(2027, "maha-navami"), date(2027, 10, 8))

    def test_holashtak_ends_on_holika_dahan(self):
        rows = {f["slug"]: f for f in fc.compute_festivals(2027)}
        self.assertEqual(rows["holashtak"]["date"], date(2027, 3, 14))
        self.assertEqual(rows["holashtak"]["details"]["end_date"], rows["holika-dahan"]["date"].isoformat())

    def test_govardhan_kashi_note(self):
        g = next(f for f in fc.compute_festivals(2027) if f["slug"] == "govardhan-puja")
        self.assertEqual(g["details"].get("kashi_date"), "2027-10-31")
        from core.utils.festival_text_hi import note_hi
        self.assertIn("काशी में गोवर्धन पूजा", note_hi(g["note"]))


class AbhiAndToolsTests(TestCase):
    """The "अभी" card, Mera Panchang, the shubh checker, the tithi finder and the calendar files."""

    def test_abhi_windows_and_verdict(self):
        from core.utils import aaj_panchang as ap, abhi, cities
        place = cities.get("varanasi")
        c = ap.city_day(place, date(2026, 12, 18))
        rows = abhi.windows(c, place)
        groups = {r["g"] for r in rows}
        self.assertTrue({"kaal", "muhurat", "chog", "hora", "limb"} <= groups)
        self.assertTrue(all(r["e"] > r["s"] for r in rows))
        rahu = next(r for r in rows if r["n"][0] == "Rahu Kaal")
        self.assertEqual(rahu["k"], "avoid")
        panchak = [r for r in rows if r["n"][0] == "Panchak"]
        self.assertTrue(all(r["k"] == "neutral" for r in panchak))        # only restricts a few things
        lines = abhi.verdict(c)
        self.assertTrue(any(icon == "⏰" for icon, _, _ in lines))
        self.assertTrue(all(hi and not any(ch.isascii() and ch.isalpha() for ch in hi.replace("Rahu", ""))
                            for icon, _, hi in lines if icon in ("⏰", "🧭")))

    def test_pages(self):
        for url in ("/mera-panchang/", "/hi/mera-panchang/", "/panchang-ganit/", "/hi/panchang-ganit/",
                    "/kya-aaj-shubh-hai/", "/hi/kya-aaj-shubh-hai/baal-katwana/", "/kya-aaj-shubh-hai/yatra/",
                    "/hi/shraddh-tithi/?date=2019-03-12", "/tithi-janmdin/?date=1990-08-15&time=08:30",
                    "/aaj-ka-panchang/new-york/", "/hi/aaj-ka-choghadiya/london/"):
            self.assertEqual(self.client.get(url).status_code, 200, url)
        self.assertEqual(self.client.get("/kya-aaj-shubh-hai/no-such/").status_code, 404)
        r = self.client.get("/hi/aaj-ka-panchang/")
        self.assertContains(r, "data-abhi")
        self.assertContains(r, "data-vpbar")

    def test_tithi_finder(self):
        from core.utils import tithi_finder as tf
        r = tf.find(date(2019, 3, 12), None, "shraddh", date(2026, 12, 18))
        self.assertEqual(r["tithi"][0], "Shukla Shashthi")
        self.assertEqual(r["masa"], "Phalguna")
        self.assertEqual(r["dates"][0]["date"], date(2027, 3, 13))
        self.assertEqual(len(r["pitru"]), 5)
        self.assertIsNone(tf.find(date(1800, 1, 1)))

    def test_shubh_check_haircut_rule(self):
        from core.utils import shubh_check as sc, cities
        v = cities.get("varanasi")
        r = sc.check("baal-katwana", date(2026, 12, 18), v["lat"], v["lon"], v["tz"], v)
        self.assertFalse(r["tomorrow"]["ok"])                       # Saturday
        self.assertTrue(all(((d.weekday() + 1) % 7) in sc.KSHAUR["weekdays"] for d in r["next"]))

    def test_calendar_files(self):
        r = self.client.get("/vrat-calendar.ics?lang=hi")
        self.assertEqual(r.status_code, 200)
        body = r.content.decode()
        self.assertIn("BEGIN:VCALENDAR", body)
        self.assertIn("एकादशी", body)
        r = self.client.get("/festivals/2027/holi/remind.ics")
        self.assertIn("DTSTART;VALUE=DATE:20270322", r.content.decode())

    def test_festival_next_redirects_to_upcoming_year(self):
        r = self.client.get("/festivals/holi/")
        self.assertEqual(r.status_code, 302)
        self.assertRegex(r["Location"], r"/festivals/20\d\d/holi/$")

    def test_naam_rashi(self):
        j = self.client.get("/api/naam-rashi/?name=Rahul").json()
        self.assertTrue(j["ok"])
        self.assertEqual((j["rashi"], j["nak"]), (6, 13))            # Tula, Chitra


from unittest import mock  # noqa: E402


class GemstoneTests(TestCase):
    """Gemstones by the chart (core/utils/gemstones.py), the free kundali section and the /rashi-ratna/ pages."""

    def test_lagna_rule(self):
        from core.utils import gemstones as g
        aries = g.for_lagna(0)
        self.assertEqual([(x["planet"], x["role"]) for x in aries["good"]],
                         [("Mars", "life"), ("Sun", "punya"), ("Jupiter", "bhagya")])
        self.assertTrue(aries["good"][2]["mixed"])                  # Jupiter also rules the 12th for Aries
        self.assertEqual([x["planet"] for x in aries["avoid"]], ["Mercury"])
        taurus = g.for_lagna(1)
        self.assertTrue(next(x for x in taurus["good"] if x["planet"] == "Saturn")["yogakaraka"])
        for asc in range(12):
            r = g.for_lagna(asc)
            names = [x["planet"] for x in r["good"]] + [x["planet"] for x in r["avoid"]] + r["neutral"]
            self.assertEqual(sorted(names), sorted(g.SEVEN))       # every planet in exactly one group
            self.assertNotIn("Rahu", names)
            self.assertEqual(r["good"][0]["role"], "life")
            for a in r["avoid"]:
                self.assertTrue(set(a["houses"]) & {6, 8, 12})

    def test_every_gem_has_its_text(self):
        from core.utils import gemstones as g, gem_text as gt, gem_facts as gf
        for p in g.ORDER:
            x, t = g.GEMS[p], gt.GEM_TEXT[p]
            self.assertNotIn("upratna", x)                           # not a planetary substitute in the texts
            for k in ("name", "metal", "finger", "day", "daan"):
                self.assertTrue(x[k][0] and x[k][1], (p, k))
            for k in ("intro", "judge", "fakes"):
                self.assertGreater(len(t[k][0]), 150, (p, k))        # written out, not one-liners
                self.assertTrue(t[k][1], (p, k))
            self.assertTrue(t["varieties"] and all("₹" in v[2][0] for v in t["varieties"]))
            self.assertIn(p, gf.SANSKRIT)
            self.assertIn(x["slug"], gt.PHOTOS)

    def test_wearing_dates(self):
        from datetime import date
        from core.utils import cities, gem_facts as gf
        place = cities.get("varanasi")
        for planet in ("Jupiter", "Saturn", "Moon"):
            ds = gf.wearing_dates(planet, place, date(2027, 1, 1))
            self.assertTrue(ds, planet)
            for d in ds:
                self.assertEqual((d["date"].weekday() + 1) % 7, gf.DAY_OF[planet])
                self.assertGreaterEqual(d["date"], date(2027, 1, 1))
                self.assertLess(d["sunrise"], d["hora_end"])

    def test_no_seller_links(self):
        for url in ("/rashi-ratna/", "/rashi-ratna/dhanu/"):
            res = self.client.get(url)
            self.assertNotContains(res, "sponsored")
            self.assertNotContains(res, "affiliate", status_code=200)
        self.assertContains(self.client.get("/rashi-ratna/"), 'href="https://www.gia.edu/report-check-landing"')

    def test_guide_pages(self):
        res = self.client.get("/rashi-ratna/")
        self.assertContains(res, "Which Gemstone Should I Wear According to My Kundali")
        self.assertContains(res, '"@type":"FAQPage"')
        self.assertContains(res, "Jataka Parijata")
        self.assertContains(res, "माणिक्यं तरणेः")                     # the verse itself
        self.assertContains(res, "pandit")
        self.assertContains(res, "pakki")
        self.assertContains(res, "SAMPLE")                                # the sample lab report, clearly marked
        self.assertContains(res, "img/gems/ruby.jpg")
        self.assertContains(res, "commons.wikimedia.org")
        self.assertContains(res, "December 2026")
        self.assertNotContains(res, "scientific")
        hi = self.client.get("/hi/rashi-ratna/")
        self.assertContains(hi, "कौन सा रत्न धारण करना चाहिए")
        self.assertContains(hi, "Varanasi Panchang")
        self.assertContains(res, '"@type":"Article"')
        self.assertContains(res, "Lagna, Rashi and Zodiac Sign")
        self.assertContains(res, "<em>Brihat Samhita</em>")
        self.assertNotContains(res, "127.0.0.1")
        self.assertNotContains(hi, "भावेश")
        self.assertNotContains(hi, "लग्नेश")
        home = self.client.get("/")
        self.assertContains(home, 'href="/rashi-ratna/"')                 # in the main menu
        self.assertContains(home, "data-nav-mera hidden")               # My Panchang shows only once customised
        self.assertContains(self.client.get("/rashifal/mesh/"), "/rashi-ratna/mesh/")
        taurus = self.client.get("/rashi-ratna/vrishabh/")
        self.assertContains(taurus, "yogakaraka")                       # Saturn for Taurus: a paragraph unique to the sign
        sign = self.client.get("/hi/rashi-ratna/mesh/")
        self.assertContains(sign, "मेष लग्न का रत्न")
        self.assertContains(sign, "मूंगा")
        self.assertEqual(self.client.get("/rashi-ratna/nosuch/").status_code, 404)
        self.assertContains(self.client.get("/sitemap-rashi-ratna.xml"), "/rashi-ratna/meen/")

    def test_kundali_page_shows_gems_free(self):
        user = User.objects.create_user("gem1", "g@example.com", "x-pass-12345")
        k = _kundali(user)
        self.client.force_login(user)
        res = self.client.get(f"/kundali/{k.id}/")
        self.assertFalse(res.context["unlocked"])
        gems = res.context["chart_yogas"]["gems"]
        self.assertTrue(gems and gems["good"])
        self.assertContains(res, 'id="gemstones"')
        self.assertContains(res, "Gemstones for your kundali")
        self.assertContains(self.client.get(f"/hi/kundali/{k.id}/"), "आपकी कुंडली के अनुसार रत्न")


class ThinPageIndexTests(TestCase):
    """AdSense "low value content" (20 Dec 2026): far-off day pages and the per-city choghadiya / hora copies stay
    usable but out of the index and the sitemap (utils/seo_years.py)."""

    def test_day_pages(self):
        from datetime import timedelta
        from django.utils import timezone as djtz
        today = djtz.now().date()
        near = self.client.get(f"/panchang/date/{(today + timedelta(days=10)).isoformat()}/")
        far = self.client.get(f"/panchang/date/{(today + timedelta(days=200)).isoformat()}/")
        self.assertNotContains(near, "noindex")
        self.assertContains(far, 'content="noindex, follow"')

    def test_city_periods(self):
        self.assertNotContains(self.client.get("/aaj-ka-choghadiya/"), "noindex")
        self.assertContains(self.client.get("/aaj-ka-choghadiya/delhi/"), 'content="noindex, follow"')
        self.assertContains(self.client.get("/aaj-ki-hora/delhi/"), 'content="noindex, follow"')

    def test_sitemaps_trimmed(self):
        from core.sitemaps import DailyPanchangSitemap, DayPeriodsSitemap
        self.assertLessEqual(len(DailyPanchangSitemap().items()), 70)
        self.assertEqual(len(DayPeriodsSitemap().items()), 2)
