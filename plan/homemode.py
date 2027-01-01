import re
from datetime import timedelta
from decimal import Decimal, InvalidOperation

from django import forms
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone

from notifications.services import notify_staff
from thrift.models import ThriftItem

from .billing_models import HomeMode
from .featured import is_featured
from .feeds import SECTIONS
from .models import PaymentRequest
from wangapi.utils import decorate_objects

def home_modes():
    paid = PaymentRequest.objects.filter(
        plan="featured", approved=True,
        created_at__gte=timezone.now() - timedelta(days=30)).values("user")
    return HomeMode.objects.filter(enabled=True, user__in=paid).select_related("user").order_by("label")


class HomeModeForm(forms.ModelForm):
    class Meta:
        model = HomeMode
        fields = ["label", "enabled"]


@login_required(login_url="wangapi_login")
def mode_edit(request):
    if not is_featured(request.user):
        return redirect("packages")
    mode = HomeMode.objects.filter(user=request.user).first() or HomeMode(user=request.user)
    form = HomeModeForm(request.POST or None, instance=mode)
    if request.method == "POST" and form.is_valid():
        mode = form.save()
        notify_staff(f"{request.user.username} set the homepage button '{mode.label}'.",
                     reverse("admin:plan_homemode_change", args=[mode.pk]))
        messages.success(request, "Saved.")
        return redirect("mode_edit")
    return render(request, "plan/mode_edit.html", {"form": form})


def number(value):
    found = re.search(r"\d+(\.\d+)?", str(value).replace(",", ""))
    return Decimal(found.group()) if found else None


def mode_page(request, username):
    mode = get_object_or_404(home_modes(), user__username=username)
    owner = mode.user
    try:
        amount = Decimal(request.GET.get("amount", "0"))
    except InvalidOperation:
        amount = Decimal(0)
    if not amount.is_finite():
        amount = Decimal(0)

    posts = []
    for model, _ in SECTIONS.values():
        if model is ThriftItem:
            posts += ThriftItem.objects.live().filter(seller__user=owner).prefetch_related("photos")
        else:
            posts += model.objects.filter(Q(batch__user=owner) | Q(feed__user=owner))

    items = []
    for post in posts:
        day = getattr(post, "event_date", None)
        if day and (day.date() if hasattr(day, "date") else day) < timezone.localdate():
            continue
        price = number(post.price)
        if amount > 0 and (price is None or price > amount):
            continue
        if isinstance(post, ThriftItem):
            first = next(iter(post.photos.all()), None)
            image = first.image if first else None
        else:
            image = post.image
        post.picture = image.url if image else ""
        post.visit = getattr(post, "link", "") or getattr(post, "website", "")
        items.append(post)

    decorate_objects(request.user, items)
    for post in items:
        post.share = f"{request.path}#post-{post.kind}-{post.pk}"
    return render(request, "plan/mode_page.html",
                  {"mode": mode, "items": items, "amount": amount})