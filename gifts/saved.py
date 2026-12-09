from django.conf import settings
from django.db.models import Count

from .models import GiftBookmark
from .services import GiftsUnavailable, get_products


def saved_gifts_for(user):

    if not settings.GIFTS_ENABLED or not user.is_authenticated:
        return []

    ids = list(
        GiftBookmark.objects.filter(user=user)
        .order_by("-created_at")
        .values_list("product_id", flat=True)
    )
    if not ids:
        return []

    try:
        catalogue = {p["id"]: p for p in get_products()}
    except GiftsUnavailable:
        return []

    counts = {
        row["product_id"]: row["n"]
        for row in GiftBookmark.objects.filter(product_id__in=ids)
        .values("product_id")
        .annotate(n=Count("id"))
    }
    return [
        {**catalogue[i], "saved": True, "saves": counts.get(i, 0)}
        for i in ids
        if i in catalogue
    ]
