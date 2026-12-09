from decimal import Decimal
from unittest.mock import patch

from django.core.cache import cache
from django.test import TestCase, override_settings
from django.conf import settings
from gifts import services
from gifts.services import GiftsUnavailable

BASE = dict(
    GIFTS_ENABLED=True,
    GIFTS_SOURCE="mock",
    GIFTS_CACHE_SECONDS=300,
    GIFTS_STORE_PUBLIC_URL="https://www.purpink.co.ke",
)

TEST_STORAGES = {
    **settings.STORAGES,
    "staticfiles": {
        "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage",
    },
}

@override_settings(**BASE, STORAGES=TEST_STORAGES)
class GiftsTests(TestCase):
    def setUp(self):
        cache.clear()

    def test_normalize_shapes_products(self):
        products = services.get_products()
        self.assertEqual(len(products), 8)
        rose = products[0]
        self.assertEqual(rose["price"], Decimal("2500.0"))
        self.assertEqual(rose["url"], "https://www.purpink.co.ke/products/pink-rose-bouquet")

    def test_price_filter(self):
        products = services.get_products()
        cheap = services.filter_by_price(products, None, Decimal("1000"))
        self.assertTrue(all(p["price"] <= 1000 for p in cheap))
        mid = services.filter_by_price(products, Decimal("1000"), Decimal("3000"))
        self.assertTrue(all(1000 <= p["price"] <= 3000 for p in mid))

    def test_bad_price_input_is_ignored(self):
        for junk in ["", "abc", "-5", "NaN", "inf"]:
            self.assertIsNone(services.parse_price(junk))
        self.assertEqual(services.parse_price("1,500"), Decimal("1500"))

    def test_page_renders_and_filters(self):
        resp = self.client.get("/gifts/", {"amount": "1000"})
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Scented Candle")
        self.assertNotContains(resp, "Pink Rose Bouquet")

    def test_no_match_message(self):
        resp = self.client.get("/gifts/", {"amount": "1"})
        self.assertContains(resp, "Unfortunately no gifts within your budget AS OF NOW")

    @override_settings(GIFTS_ENABLED=False)
    def test_switched_off_is_404(self):
        self.assertEqual(self.client.get("/gifts/").status_code, 404)

    def test_unavailable_shows_friendly_message(self):
        with patch("gifts.views.get_products", side_effect=GiftsUnavailable("boom")):
            resp = self.client.get("/gifts/")
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "unavailable right now")
