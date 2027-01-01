import csv
import io
import re
from datetime import timedelta

from django import forms
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.db import transaction
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone

from activities.models import Activity
from eventful.models import Eventful
from food.models import Item, PrivateChef
from notifications.services import notify, notify_staff
from punguza.models import Joint, Punguza
from recipes.forms import check_photos
from recipes.models import ChefProfile
from students.models import Students
from thrift.models import ThriftItem
from .codes import code_used

from .models import ModeBatch, PaymentRequest

PRICE, MAX_ROWS, PAY_NUMBER = 20, 20, "0185393444"
LINKS = ["instagram", "twitter", "tiktok", "website"]


SECTIONS = {
    "food": ("Food & Drinks", Item,
             ["name", "price", "category", "place", "area", "description", *LINKS]),
    "chefs": ("Private chefs", PrivateChef,
              ["name", "price_text", "price_min", "description", "phone", "location", *LINKS]),
    "activities": ("Activities", Activity,
                   ["name", "price", "location", "area", "description", *LINKS]),
    "events": ("Events", Eventful,
               ["name", "price", "category", "location", "area", "description",
                "one_time", "event_date", *LINKS, "tickets"]),
    "drinks": ("Nitapunguza: in stores", Punguza,
               ["name", "price", "place", "description", *LINKS]),
    "joints": ("Nitapunguza: joints", Joint,
               ["name", "location", "price", "tag", "happy_from", "happy_to",
                "description", *LINKS]),
    "students": ("Student offers", Students,
                 ["name", "price", "og_price", "discount", "discount_note",
                  "location", "area", "description", "website"]),
}


def is_featured(user):
    return PaymentRequest.objects.filter(
        user=user, plan="featured", approved=True,
        created_at__gte=timezone.now() - timedelta(days=30)).exists()


def check_rows(request, model, columns, errors):
    sheet = request.FILES.get("sheet")
    if not sheet:
        errors.append("Choose your spreadsheet (CSV).")
        return []
    raw = sheet.read()
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw.decode("cp1252", errors="replace")
    rows = [r for r in csv.DictReader(io.StringIO(text))
            if any(isinstance(v, str) and v.strip() for v in r.values())]
    if not 1 <= len(rows) <= MAX_ROWS:
        errors.append(f"Add between 1 and {MAX_ROWS} rows.")
        return []

    Form = forms.modelform_factory(model, fields=[*columns, "image"])
    photos = {f.name.lower(): f for f in request.FILES.getlist("photos")}
    ready = []
    for number, raw_row in enumerate(rows, start=2):
        row = {(k or "").strip().lower(): (v or "").strip()
               for k, v in raw_row.items() if k}
        for key in ("category", "tag"):
            if key == "tag" or model is Item:
                row[key] = row.get(key, "").lower()
        if "area" in columns and not row.get("area"):
            row["area"] = "Nairobi"
        if "one_time" in columns:
            row["one_time"] = row.get("one_time", "").lower() in ("yes", "true", "1")

        photo = photos.get(row.get("photo", "").lower())
        if not photo:
            errors.append(f"Row {number}: add exactly one uploaded photo name.")
            continue
        try:
            photo.seek(0)
            photo = check_photos([photo])[0]
        except ValidationError as error:
            errors.append(f"Row {number}: {error.messages[0]}")
            continue
        form = Form(data=row, files={"image": photo})
        if "event_date" in form.fields:
            form.fields["event_date"].input_formats = ["%Y-%m-%d", "%d/%m/%Y"]
        if form.is_valid():
            ready.append(form)
        else:
            for field, problems in form.errors.items():
                errors.append(f"Row {number}, {field}: {problems[0]}")
    return ready


@login_required(login_url="wangapi_login")
def mass_post(request):
    template = request.GET.get("template")
    if template in SECTIONS:
        response = HttpResponse(content_type="text/csv")
        response["Content-Disposition"] = f'attachment; filename="{template}-template.csv"'
        csv.writer(response).writerow([*SECTIONS[template][2], "photo"])
        return response

    seller = ChefProfile.objects.filter(user=request.user).first()
    if not request.user.is_staff and (seller is None or not seller.is_approved):
        return redirect(f"{reverse('recipes:apply')}?for=thrift")

    errors = []
    section = request.POST.get("section", "food")
    featured = is_featured(request.user)
    if request.method == "POST" and section in SECTIONS:
        label, model, columns = SECTIONS[section]
        ready = check_rows(request, model, columns, errors)
        phone = request.POST.get("phone", "").replace(" ", "")
        code = request.POST.get("code", "").strip().upper()
        amount = 0 if featured else len(ready) * PRICE
        if ready and not errors and amount:
            if not re.fullmatch(r"(\+?254|0)[17]\d{8}", phone):
                errors.append("Enter the M-Pesa number you paid from.")
            elif not re.fullmatch(r"[A-Z0-9]{10}", code):
                errors.append(f"Pay KSH {amount} and enter the 10-character M-Pesa code.")
            elif code_used(code):
                errors.append("That M-Pesa code has already been used.")
            elif ModeBatch.objects.filter(user=request.user, amount__gt=0,
                                          verified=False, rejected=False).exists():
                errors.append("Your last payment is still being checked.")
        if ready and not errors:
            with transaction.atomic():
                batch = ModeBatch.objects.create(
                    user=request.user, section=label, amount=amount,
                    phone=phone, code=code if amount else None, verified=not amount)
                for form in ready:
                    item = form.save(commit=False)
                    item.batch = batch
                    item.save()
                    form.save_m2m()
            text = f"{len(ready)} posts added to {label}."
            if amount:
                text += " They show as unverified until we confirm your payment."
                notify_staff(
                    f"{request.user.username} ({phone}) says they paid KSH {amount} "
                    f"to post {len(ready)} in {label}. Code {code}.",
                    reverse("admin:plan_modebatch_change", args=[batch.pk]))
            notify(request.user, text)
            messages.success(request, text)
            return redirect("business", username=request.user.username)

    return render(request, "plan/mass_post.html", {
        "sections": [(k, v[0]) for k, v in SECTIONS.items()], "section": section,
        "errors": errors, "price": 0 if featured else PRICE, "number": PAY_NUMBER,
    })


def business(request, username):
    owner = get_object_or_404(get_user_model(), username=username)
    groups = []
    for key, (label, model, _) in SECTIONS.items():
        items = list(model.objects.filter(batch__user=owner))
        for item in items:
            item.section_key = key
        groups.append((label, items))
    groups.append(("Thrifting & Others", list(
        ThriftItem.objects.live().filter(seller__user=owner).prefetch_related("photos"))))
    return render(request, "plan/business.html", {"owner": owner, "groups": groups})

@login_required(login_url="wangapi_login")
def post_one(request):
    seller = ChefProfile.objects.filter(user=request.user).first()
    if not request.user.is_staff and (seller is None or not seller.is_approved):
        return redirect(f"{reverse('recipes:apply')}?for=thrift")

    section = request.GET.get("section")
    if section not in SECTIONS:
        section = "food"
    label, model, columns = SECTIONS[section]
    Form = forms.modelform_factory(model, fields=[*columns, "image"])
    price = 0 if is_featured(request.user) else PRICE
    errors, files = [], None

    if request.method == "POST":
        photo = request.FILES.get("image")
        try:
            if not photo:
                raise ValidationError("Add a photo.")
            files = {"image": check_photos([photo])[0]}
        except ValidationError as error:
            errors.append(error.messages[0])

    form = Form(request.POST or None, files)
    if "event_date" in form.fields:
        form.fields["event_date"].widget = forms.DateInput(attrs={"type": "date"})

    if request.method == "POST" and form.is_valid() and not errors:
        phone = request.POST.get("phone", "").replace(" ", "")
        code = request.POST.get("code", "").strip().upper()
        if price:
            if not re.fullmatch(r"(\+?254|0)[17]\d{8}", phone):
                errors.append("Enter the M-Pesa number you paid from.")
            elif not re.fullmatch(r"[A-Z0-9]{10}", code):
                errors.append("Enter the 10-character M-Pesa code.")
            elif code_used(code):
                errors.append("That M-Pesa code has already been used.")
        if not errors:
            with transaction.atomic():
                batch = ModeBatch.objects.create(
                    user=request.user, section=label, amount=price, phone=phone,
                    code=code if price else None, verified=not price)
                item = form.save(commit=False)
                item.batch = batch
                item.save()
                form.save_m2m()
            if price:
                notify_staff(
                    f"{request.user.username} ({phone}) says they paid KSH {price} "
                    f"for 1 post in {label}. Code {code}.",
                    reverse("admin:plan_modebatch_change", args=[batch.pk]))
            messages.success(request, f"Your post was added to {label}.")
            return redirect("business", username=request.user.username)

    return render(request, "plan/post_one.html", {
        "sections": [(k, v[0]) for k, v in SECTIONS.items()], "section": section,
        "form": form, "errors": errors, "price": price, "number": PAY_NUMBER})