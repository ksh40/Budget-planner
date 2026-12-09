from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.db import IntegrityError, transaction
from django.db.models import Count
from django.http import Http404, JsonResponse
from django.shortcuts import render
from django.views.decorators.http import require_POST

from .models import GiftBookmark
from .saved import saved_gifts_for
from .services import (
    GiftsUnavailable,
    filter_by_price,
    get_products,
    parse_price,
)


def _save_counts(product_ids):
    rows = (
        GiftBookmark.objects.filter(product_id__in=product_ids)
        .values("product_id")
        .annotate(n=Count("id"))
    )
    return {row["product_id"]: row["n"] for row in rows}


def gift_list(request):
    if not settings.GIFTS_ENABLED:
        raise Http404("Gifts section is switched off")

    amount = parse_price(request.GET.get("amount", ""))
    show_all = request.GET.get("all") == "1"

    try:
        products = get_products()
        unavailable = False
    except GiftsUnavailable:
        products = []
        unavailable = True

    budgeting = amount is not None and not show_all
    shown = filter_by_price(products, max_price=amount) if budgeting else products

    ids = [p["id"] for p in shown]
    counts = _save_counts(ids) if ids else {}
    saved_ids = set()
    if ids and request.user.is_authenticated:
        saved_ids = set(
            GiftBookmark.objects.filter(user=request.user, product_id__in=ids)
            .values_list("product_id", flat=True)
        )

    cards = []
    for p in shown:
        card = {**p, "saved": p["id"] in saved_ids, "saves": counts.get(p["id"], 0)}
        if budgeting:
            card["change"] = amount - p["price"]
        cards.append(card)

    return render(
        request,
        "gifts/gifts.html",
        {
            "products": cards,
            "amount": amount,
            "show_all": show_all,
            "unavailable": unavailable,
            "total_count": len(products),
        },
    )


@login_required(login_url="wangapi_login")
def saved_gifts_page(request):
    """Standalone 'Saved Gifts' page."""
    if not settings.GIFTS_ENABLED:
        raise Http404("Gifts section is switched off")
    return render(
        request,
        "gifts/saved.html",
        {"products": saved_gifts_for(request.user)},
    )


@require_POST
def toggle_bookmark(request):
    if not settings.GIFTS_ENABLED:
        raise Http404("Gifts section is switched off")
    if not request.user.is_authenticated:
        return JsonResponse({"error": "login_required"}, status=401)

    product_id = (request.POST.get("product_id") or "").strip()
    if not product_id or len(product_id) > 255:
        return JsonResponse({"error": "bad_request"}, status=400)

    # Fewer database round trips than before: one DELETE (no SELECT first),
    # then at most one INSERT, then one COUNT.
    deleted, _ = GiftBookmark.objects.filter(
        user=request.user, product_id=product_id
    ).delete()

    if deleted or request.POST.get("mode") == "remove":
        saved = False
    else:
        # Only allow saving products that really exist in the Purpink catalogue.
        try:
            known = {p["id"] for p in get_products()}
        except GiftsUnavailable:
            return JsonResponse({"error": "unavailable"}, status=503)
        if product_id not in known:
            return JsonResponse({"error": "unknown_product"}, status=400)
        try:
            with transaction.atomic():
                GiftBookmark.objects.create(user=request.user, product_id=product_id)
        except IntegrityError:
            pass  # double tap: it is already saved
        saved = True

    count = GiftBookmark.objects.filter(product_id=product_id).count()
    return JsonResponse({"saved": saved, "count": count})
