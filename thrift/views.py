from decimal import Decimal
from urllib.parse import urlencode

from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse

from notifications.services import notify, notify_staff
from plan.utils import get_budget
from recipes.forms import check_photos
from recipes.models import ChefProfile, Status
from wangapi.utils import THRIFT_KIND, decorate_items

from .forms import ThriftForm, ThriftReportForm
from django.contrib import messages
from .models import ThriftItem, ThriftPhoto, ThriftReport, BulkBatch
from .bulk import PAY_NUMBER, PRICE, free_left, payment_error

PAGE_SIZE = 12  


def _verify_url():
    return f"{reverse('recipes:apply')}?for=thrift"


def _plain(amount):
    return f"{amount.normalize():f}"


def thrift_list(request):

    amount, show_all = get_budget(request)
    amount = min(amount, Decimal(10**9))

    live = ThriftItem.objects.live().select_related("seller__user","batch").prefetch_related("photos")
    category = request.GET.get("category", "")
    if category in ThriftItem.Category.values:
        live = live.filter(category=category)
    else:
        category = ""

    if show_all:
        qs = live.order_by("price", "-created_at")
    elif amount > 0:
        qs = live.within_budget(amount).order_by("-price", "-created_at")
    else:
        qs = live.none()

    page_number = request.GET.get("page")
    focus = request.GET.get("focus", "")
    if not page_number and focus.isascii() and focus.isdigit():
        ids = list(qs.values_list("pk", flat=True))
        if int(focus) in ids:
            page_number = ids.index(int(focus)) // PAGE_SIZE + 1
    page = Paginator(qs, PAGE_SIZE).get_page(page_number)
    items = list(page.object_list)
    for item in items:
        item.change = amount - item.price
    decorate_items(request.user, items, THRIFT_KIND)

    params = {}
    if amount > 0:
        params["amount"] = _plain(amount)
    if show_all:
        params["all"] = 1
    category_links = [{"label": "All", "url": "?" + urlencode(params), "active": not category}]
    for value, label in ThriftItem.Category.choices:
        category_links.append({
            "label": label,
            "url": "?" + urlencode({**params, "category": value}),
            "active": category == value,
        })
    base = urlencode({**params, **({"category": category} if category else {})})

    chef = None
    if request.user.is_authenticated:
        chef = ChefProfile.objects.filter(user=request.user).first()
    post_url = reverse("thrift:create") if chef and chef.is_approved else _verify_url()

    return render(request, "thrift/thrift_list.html", {
        "items": items,
        "page_obj": page,
        "amount": amount,
        "show_all": show_all,
        "show_change": not show_all,
        "category": category,
        "category_links": category_links,
        "page_prefix": f"?{base}&" if base else "?",
        "show_all_url": "?" + urlencode({**params, "all": 1}),
        "post_url": post_url,
    })


def _limit_reached(request):
    messages.error(
        request,
        "Umejaza all your thrift spaces. Delete a post, pay KSH 20 per new post or check our other packages.",
    )
    return redirect("wangapi_profile")


@login_required(login_url="wangapi_login")
def thrift_create(request):
    seller = ChefProfile.objects.filter(user=request.user).first()
    if seller is None or not seller.is_approved:
        return redirect(_verify_url())

    form = ThriftForm(request.POST or None)
    photo_errors, pay_error = [], None
    if request.method == "POST":
        try:
            files = check_photos(request.FILES.getlist("photos"))
        except ValidationError as error:
            photo_errors = error.messages
        if form.is_valid() and not photo_errors:
            phone = request.POST.get("phone", "").replace(" ", "")
            code = request.POST.get("code", "").strip().upper()
            with transaction.atomic():
                ChefProfile.objects.select_for_update().get(pk=seller.pk)
                pay = free_left(seller) == 0
                pay_error = payment_error(seller, phone, code, PRICE) if pay else None
                if not pay_error:
                    batch = None
                    if pay:
                        batch = BulkBatch.objects.create(
                            seller=seller, paid_posts=1, amount=PRICE,
                            code=code, phone=phone)
                    item = form.save(commit=False)
                    item.seller = seller
                    item.status = Status.APPROVED
                    item.batch = batch
                    item.save()
                    for position, f in enumerate(files):
                        ThriftPhoto.objects.create(item=item, image=f, position=position)
            if not pay_error:
                text = f"Your thrift \u201c{item.name}\u201d iko live."
                if batch:
                    text += " It shows as unverified until we confirm your payment."
                    notify_staff(
                        f"{request.user.username} ({phone}) says they paid KSH {PRICE}. "
                        f"M-Pesa code {code}.",
                        reverse("admin:thrift_bulkbatch_change", args=[batch.pk]),
                    )
                notify(request.user, text)
                notify_staff(
                    f"New thrift \u201c{item.name}\u201d from {request.user.username}.",
                    reverse("admin:thrift_thriftitem_change", args=[item.pk]),
                )
                return redirect("wangapi_profile")

    return render(request, "thrift/thrift_form.html", {
        "form": form, "photo_errors": photo_errors, "pay_error": pay_error,
        "pay": free_left(seller) == 0, "price": PRICE, "number": PAY_NUMBER,
    })

@login_required(login_url="wangapi_login")
def thrift_edit(request, pk):
    item = get_object_or_404(
        ThriftItem.objects.prefetch_related("photos"), pk=pk, seller__user=request.user
    )
    existing = list(item.photos.all())
    form = ThriftForm(request.POST or None, instance=item)
    photo_errors = []

    if request.method == "POST":
        remove_ids = {int(i) for i in request.POST.getlist("remove_photo") if i.isdigit()}
        keep = [p for p in existing if p.pk not in remove_ids]
        files = request.FILES.getlist("photos")
        try:
            files = check_photos(files, keep=len(keep))
        except ValidationError as error:
            photo_errors = error.messages
        if form.is_valid() and not photo_errors:
            with transaction.atomic():
                item = form.save()
                for p in existing:
                    if p.pk in remove_ids:
                        p.delete()
                position = 0
                for p in keep:
                    if p.position != position:
                        p.position = position
                        p.save(update_fields=["position"])
                    position += 1
                for f in files:
                    ThriftPhoto.objects.create(item=item, image=f, position=position)
                    position += 1
            notify(request.user, f"Your thrift \u201c{item.name}\u201d was updated.")
            notify_staff(
                f"Thrift \u201c{item.name}\u201d was edited by {request.user.username}.",
                reverse("admin:thrift_thriftitem_change", args=[item.pk]),
            )
            return redirect("wangapi_profile")

    return render(request, "thrift/thrift_form.html", {
        "form": form, "photo_errors": photo_errors, "item": item, "photos": existing,
    })


@login_required(login_url="wangapi_login")
def thrift_delete(request, pk):
    item = get_object_or_404(ThriftItem, pk=pk, seller__user=request.user)
    if request.method == "POST":
        item.delete()
        return redirect("wangapi_profile")
    return render(request, "thrift/thrift_confirm_delete.html", {"item": item})


@login_required(login_url="wangapi_login")
def thrift_report(request, pk):
    item = get_object_or_404(ThriftItem.objects.live().select_related("seller__user"), pk=pk)
    if item.seller.user_id == request.user.id:
        return redirect("thrift:list")
    if ThriftReport.objects.filter(item=item, user=request.user).exists():
        notify(request.user, f"You already reported \u201c{item.name}\u201d. We are looking at it.")
        return redirect("thrift:list")

    form = ThriftReportForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        report = form.save(commit=False)
        report.item = item
        report.user = request.user
        try:
            report.save()
        except IntegrityError:
            return redirect("thrift:list")
        notify(request.user, "Thanks for the report. We will look at it.")
        notify_staff(
            f"Thrift \u201c{item.name}\u201d was reported ({report.get_reason_display()}).",
            reverse("admin:thrift_thriftitem_change", args=[item.pk]),
        )
        return redirect("thrift:list")
    return render(request, "thrift/thrift_report.html", {"form": form, "item": item})
