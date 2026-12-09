"""
Fetches products (from Shopify, or from a local fake file while testing),
turns them into one simple shape, caches them, and filters by price.

No database models on purpose: products are fetched and shown, never saved,
so they can't leak into the rest of the site.
"""
import json
import logging
from decimal import Decimal, InvalidOperation
from pathlib import Path

import requests
from django.conf import settings
from django.core.cache import cache

logger = logging.getLogger(__name__)

CACHE_KEY = "gifts:products"
STALE_KEY = "gifts:products:stale"  
STALE_SECONDS = 60 * 60 * 24
MAX_PAGES = 5  
MOCK_FILE = Path(__file__).resolve().parent / "fixtures" / "sample_products.json"

QUERY = """
query GiftProducts($first: Int!, $after: String) {
  products(first: $first, after: $after) {
    pageInfo { hasNextPage endCursor }
    nodes {
      id
      title
      handle
      availableForSale
      featuredImage { url(transform: {maxWidth: 480}) altText }
      priceRange { minVariantPrice { amount currencyCode } }
    }
  }
}
"""


class GiftsUnavailable(Exception):
    """Raised when products can't be loaded (bad token, Shopify down, etc.)."""


def _normalize(node):
    """Shopify's raw product -> the only shape the card template ever sees."""
    price = node["priceRange"]["minVariantPrice"]
    image = node.get("featuredImage") or {}
    base = settings.GIFTS_STORE_PUBLIC_URL.rstrip("/")
    return {
        "id": node["id"],
        "title": node["title"],
        "price": Decimal(str(price["amount"])),
        "currency": price["currencyCode"],
        "image_url": image.get("url") or "",
        "image_alt": image.get("altText") or node["title"],
        "available": node.get("availableForSale", True),
        "url": f"{base}/products/{node['handle']}",
    }


def _fetch_mock():
    with open(MOCK_FILE, encoding="utf-8") as f:
        return json.load(f)


def _fetch_shopify():
    domain = settings.SHOPIFY_STORE_DOMAIN
    token = settings.SHOPIFY_STOREFRONT_TOKEN
    if not domain or not token:
        raise GiftsUnavailable("Shopify domain or token is not set")

    url = f"https://{domain}/api/{settings.SHOPIFY_API_VERSION}/graphql.json"
    headers = {
        "Content-Type": "application/json",
        "X-Shopify-Storefront-Access-Token": token,
    }
    nodes, cursor = [], None
    for _ in range(MAX_PAGES):
        try:
            resp = requests.post(
                url,
                json={"query": QUERY, "variables": {"first": 100, "after": cursor}},
                headers=headers,
                timeout=8,
            )
            resp.raise_for_status()
            data = resp.json()
        except (requests.RequestException, ValueError) as exc:
            raise GiftsUnavailable(f"Shopify request failed: {exc}") from exc

        if data.get("errors"):
            raise GiftsUnavailable(f"Shopify returned errors: {data['errors']}")

        block = data["data"]["products"]
        nodes.extend(block["nodes"])
        if not block["pageInfo"]["hasNextPage"]:
            break
        cursor = block["pageInfo"]["endCursor"]
    return nodes


def get_products():
    
    cached = cache.get(CACHE_KEY)
    if cached is not None:
        return cached

    try:
        raw = _fetch_mock() if settings.GIFTS_SOURCE == "mock" else _fetch_shopify()
        products = [_normalize(n) for n in raw]
    except (GiftsUnavailable, KeyError, TypeError, ValueError, InvalidOperation, OSError) as exc:
        logger.warning("Gifts: could not load products: %s", exc)
        stale = cache.get(STALE_KEY)
        if stale is not None:
            return stale
        raise GiftsUnavailable(str(exc)) from exc

    cache.set(CACHE_KEY, products, settings.GIFTS_CACHE_SECONDS)
    cache.set(STALE_KEY, products, STALE_SECONDS)
    return products


def parse_price(value):
    """'1500' -> Decimal('1500'); blank, junk or negative -> None (ignored)."""
    value = (value or "").strip().replace(",", "")
    if not value:
        return None
    try:
        number = Decimal(value)
    except InvalidOperation:
        return None
    if not number.is_finite() or number < 0:
        return None
    return number


def filter_by_price(products, min_price=None, max_price=None):
    result = []
    for p in products:
        if min_price is not None and p["price"] < min_price:
            continue
        if max_price is not None and p["price"] > max_price:
            continue
        result.append(p)
    return result
