from django.conf import settings
from django.core.cache import cache
from django.core.management.base import BaseCommand

from gifts.services import CACHE_KEY, GiftsUnavailable, get_products


class Command(BaseCommand):
    help = "Test the gifts connection (mock file or Shopify) without opening the site."

    def handle(self, *args, **options):
        cache.delete(CACHE_KEY)  # force a fresh fetch
        self.stdout.write(f"Source: {settings.GIFTS_SOURCE}")
        try:
            products = get_products()
        except GiftsUnavailable as exc:
            self.stderr.write(self.style.ERROR(f"FAILED: {exc}"))
            return
        self.stdout.write(self.style.SUCCESS(f"OK: loaded {len(products)} products"))
        for p in products[:3]:
            self.stdout.write(f"  - {p['title'][:40]} | {p['currency']} {p['price']} | {p['url']}")
