import csv
import io
import re

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.db import transaction
from django.shortcuts import redirect, render
from django.urls import reverse

from notifications.services import notify, notify_staff
from recipes.forms import check_photos
from recipes.models import ChefProfile, Status
from plan.codes import code_used
from plan.featured import is_featured

from .forms import ThriftForm
from .models import (FREE_THRIFT_LIMIT, BulkBatch, ThriftAllowance, ThriftItem, ThriftPhoto)

PRICE = 20
MAX_ROWS = 20
PAY_NUMBER = "0185393444"


def free_left(seller):
    if is_featured(seller.user):
        return MAX_ROWS
    allowance = ThriftAllowance.objects.filter(seller=seller).first()
    extra = allowance.extra_slots if allowance else 0
    used = seller.thrift_items.live().filter(feed__isnull=True).count()
    return max(0, FREE_THRIFT_LIMIT + extra - used)


def payment_error(seller, phone, code, amount):
    if not re.fullmatch(r"(\+?254|0)[17]\d{8}", phone):
        return "Enter the M-Pesa number you paid from, e.g. 0712345678."
    if not re.fullmatch(r"[A-Z0-9]{10}", code):
        return f"Pay KSH {amount} and enter the 10-character M-Pesa code."
    if code_used(code):
        return "That M-Pesa code has already been used."
    if BulkBatch.objects.filter(seller=seller, verified=False, rejected=False).exists():
        return "Your last payment is still being checked."
    return None


def read_rows(upload):
    raw = upload.read()
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw.decode("cp1252", errors="replace")
    rows = []
    for row in csv.DictReader(io.StringIO(text)):
        clean = {(k or "").strip().lower(): (v or "").strip()
                 for k, v in row.items() if isinstance(v, str) or v is None}
        if any(clean.values()):
            rows.append(clean)
    return rows


def prepare(request, errors):

    sheet = request.FILES.get("sheet")
    if not sheet:
        errors.append("Choose your spreadsheet (CSV).")
        return []
    rows = read_rows(sheet)
    if not 1 <= len(rows) <= MAX_ROWS:
        errors.append(f"Add between 1 and {MAX_ROWS} items.")
        return []

    photos = {f.name.lower(): f for f in request.FILES.getlist("photos")}
    ready = []
    for number, row in enumerate(rows, start=2):
        row["category"] = row.get("category", "").lower()
        row["gender"] = row.get("gender", "").lower()
        form = ThriftForm(data=row)
        if not form.is_valid():
            for field, problems in form.errors.items():
                errors.append(f"Row {number}, {field}: {problems[0]}")
        names = [n.strip().lower() for n in row.get("photos", "").split(";") if n.strip()]
        if len(names) != 1:
            errors.append(f"Row {number}: add exactly one photo.")
            continue
        missing = [n for n in names if n not in photos]
        if missing:
            errors.append(f"Row {number}: photo not uploaded: {', '.join(missing)}")
            continue
        try:
            for name in names:
                photos[name].seek(0)
            files = check_photos([photos[n] for n in names])
        except ValidationError as error:
            errors.append(f"Row {number}: {error.messages[0]}")
            continue
        ready.append((form, names, files))
    return ready


@login_required(login_url="wangapi_login")
def thrift_bulk(request):
    seller = ChefProfile.objects.filter(user=request.user).first()
    if seller is None or not seller.is_approved:
        return redirect(f"{reverse('recipes:apply')}?for=thrift")

    errors = []
    if request.method == "POST":
        ready = prepare(request, errors)
        code = request.POST.get("code", "").strip().upper()
        phone = request.POST.get("phone", "").replace(" ", "")
        if ready and not errors:
            with transaction.atomic():
                ChefProfile.objects.select_for_update().get(pk=seller.pk)
                free = free_left(seller)
                paid = max(0, len(ready) - free)
                amount = paid * PRICE
                problem = payment_error(seller, phone, code, amount) if paid else None
                if problem:
                    errors.append(problem)
                else:
                    batch = None
                    if paid:
                        batch = BulkBatch.objects.create(
                            seller=seller, paid_posts=paid, amount=amount,
                            code=code, phone=phone)
                    for index, (form, names, files) in enumerate(ready):
                        item = form.save(commit=False)
                        item.seller = seller
                        item.status = Status.APPROVED
                        item.batch = batch if index >= free else None
                        item.save()
                        for position, f in enumerate(files):
                            f.seek(0)
                            ThriftPhoto.objects.create(item=item, image=f, position=position)
            if not errors:
                text = f"{len(ready)} items posted."
                if paid:
                    text += f" {paid} show as unverified until we confirm your payment."
                    notify_staff(
                        f"{request.user.username} ({phone}) says they paid KSH {amount} to post "
                        f"{paid} items. M-Pesa code {code}.",
                        reverse("admin:thrift_bulkbatch_change", args=[batch.pk]),
                    )
                notify(request.user, text)
                messages.success(request, text)
                return redirect("wangapi_profile")

    return render(request, "thrift/thrift_bulk.html", {
        "errors": errors, "free": free_left(seller), "price": PRICE,
        "number": PAY_NUMBER, "max_rows": MAX_ROWS,
    })
