import ipaddress
import json
import socket
from urllib.parse import urlparse
from urllib.request import HTTPRedirectHandler, Request, build_opener

from django.conf import settings
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.html import strip_tags

from activities.models import Activity
from eventful.models import Eventful
from food.models import Item
from punguza.models import Punguza
from recipes.forms import check_photos
from recipes.models import ChefProfile, Status
from students.models import Students
from thrift.models import ThriftItem, ThriftPhoto
from .billing_models import tracked_link, is_suspended


from functools import wraps
from django.contrib.auth.decorators import login_required
from django.http import Http404
from .models import FeedSubmission, ModeBatch
from .featured import is_featured

ENDED = "Featured ended"

SOLD_OUT = "Sold out"

SECTIONS = {
    "food": (Item, ["category", "place", "area"]),
    "activities": (Activity, ["location", "area"]),
    "events": (Eventful, ["category", "location", "area", "event_date", "tickets"]),
    "punguza": (Punguza, ["place"]),
    "students": (Students, ["location", "area"]),
    "thrift": (ThriftItem, ["category"]),
}
SECTION_NAMES = {
    "food": "Food & Drinks", "activities": "Activities", "events": "Events",
    "punguza": "Nitapunguza", "students": "Student offers",
    "thrift": "Thrifting & Others",
}
def cut_off(feed):
    return not feed.code and not is_featured(feed.user)

def download(url, limit):

    def check(address):
        parts = urlparse(address)
        if parts.scheme not in ("http", "https") or not parts.hostname:
            raise ValueError("Not a web address.")
        if not settings.DEBUG:
            for info in socket.getaddrinfo(parts.hostname, None):
                if not ipaddress.ip_address(info[4][0]).is_global:
                    raise ValueError("That address is not public.")
    check(url)
    request = Request(url, headers={"User-Agent": "UkoNaNgapi feed import"})
    class CheckRedirects(HTTPRedirectHandler):
        def redirect_request(self, req, fp, code, msg, headers, newurl):
            check(newurl)
            return super().redirect_request(req, fp, code, msg, headers, newurl)

    with build_opener(CheckRedirects).open(request, timeout=10) as response:
        check(response.geturl())
        data = response.read(limit + 1)
    if len(data) > limit:
        raise ValueError("The file is too large.")
    return data


def read_feed(link):
    url = link + ("&" if "?" in link else "?") + "limit=250"
    data = json.loads(download(url, 5 * 1024 * 1024))
    base = link.split("?")[0].split("/collections/")[0]
    base = base.removesuffix("/products.json").rstrip("/")
    products = []
    for p in data["products"]:
        variants = p.get("variants") or []
        stock = [v for v in variants if v.get("available", True)]
        prices = [float(v["price"]) for v in (stock or variants) if v.get("price")]
        if not prices or not p.get("title") or not 0 < min(prices) < 1000000:
            continue
        images = p.get("images") or []
        products.append({
            "id": str(p["id"]),
            "name": p["title"],
            "price": min(prices),
            "link": f"{base}/products/{p.get('handle', '')}",
            "description": strip_tags(p.get("body_html") or "").strip()[:500],
            "image": images[0].get("src", "") if images else "",
            "available": bool(stock),
        })
    return products


def existing(feed, model):
    manager = model.objects if model is ThriftItem else model.all_objects
    return manager.filter(feed=feed)


def fill(item, product):
    
    model = type(item)
    item.name = product["name"][:model._meta.get_field("name").max_length]
    item.price = round(product["price"]) if model is ThriftItem else f"{product['price']:.2f}"
    setattr(item, "link" if model is ThriftItem else "website", tracked_link(item.feed, product))


def photo(url):
    if not url:
        return None
    try:
        data = download(url, 4 * 1024 * 1024)
        name = urlparse(url).path.rsplit("/", 1)[-1] or "product.jpg"
        return check_photos([SimpleUploadedFile(name, data, content_type="image/jpeg")])[0]
    except (OSError, ValueError, ValidationError):
        return None  # publish without a photo


def publish(feed, product, extra, owner):
    model = SECTIONS[feed.section][0]
    item = model(feed=feed, feed_ref=product["id"], **extra)
    fill(item, product)
    item.description = product["description"]
    if model is ThriftItem:
        item.seller, item.status = owner, Status.APPROVED
    else:
        item.batch = owner
    item.full_clean(exclude=["image"])
    image = photo(product["image"])
    if image and model is not ThriftItem:
        item.image = image
    item.save()
    if image and model is ThriftItem:
        ThriftPhoto.objects.create(item=item, image=image, position=0)


def sync(feed):
    if is_suspended(feed.user):
        return 0
    model = SECTIONS[feed.section][0]
    items = list(existing(feed, model))
    if not items:
        return 0
    if cut_off(feed):
        for item in items:
            if model is not ThriftItem:
                item.hidden = True
            elif item.status == Status.APPROVED:
                item.status, item.moderator_note = Status.REJECTED, ENDED
            item.save()
        return len(items)
    products = {p["id"]: p for p in read_feed(feed.link)}
    if not products:
        raise ValueError("The feed came back empty, so nothing was changed.")
    hidden = 0
    for item in items:
        product = products.get(item.feed_ref)
        show = bool(product and product["available"])
        hidden += not show
        if product:
            fill(item, product)
        if model is not ThriftItem:
            item.hidden = not show
        elif not show and item.status == Status.APPROVED:
            item.status, item.moderator_note = Status.REJECTED, SOLD_OUT
        elif show and item.moderator_note in (SOLD_OUT, ENDED):
            item.status, item.moderator_note = Status.APPROVED, ""
        item.save()
    return hidden

def owner_or_staff(view):
    @wraps(view)
    @login_required(login_url="wangapi_login")
    def wrapped(request, pk):
        sub = get_object_or_404(FeedSubmission, pk=pk)
        if not request.user.is_staff and (sub.user != request.user or not sub.approved):
            raise Http404
        return view(request, pk)
    return wrapped


@owner_or_staff
def feed_preview(request, pk):
    feed = get_object_or_404(FeedSubmission, pk=pk)
    new = request.POST.get("new_section")
    if new in SECTIONS:
        old = SECTIONS.get(feed.section)
        if new != feed.section and old and existing(feed, old[0]).exists():
            messages.error(request, "Delete the published products first, then change section.")
        else:
            feed.section = new
            feed.save(update_fields=["section"])
        return redirect("feed_preview", pk=feed.pk)
    
    errors, products, fields = [], [], []
    if is_suspended(feed.user):
          errors.append("Pay your click bill before publishing.")
    elif cut_off(feed):
        errors.append("Your Featured plan has ended. Renew to reconnect.")
    elif not feed.approved:
          errors.append("Confirm this payment first.")
 
    elif feed.section not in SECTIONS:
        errors.append("This section doesn't support feeds.")
    else:
        model, names = SECTIONS[feed.section]
        try:
            products = read_feed(feed.link)
        except (OSError, ValueError, KeyError, TypeError) as error:
            errors.append(f"Couldn't read the feed: {error}")
        done = set(existing(feed, model).values_list("feed_ref", flat=True))
        for p in products:
            p["done"] = p["id"] in done
        for name in names:
            field = model._meta.get_field(name)
            default = "Nairobi" if name == "area" else ""
            fields.append({
                "name": name, "label": field.verbose_name.capitalize(),
                "value": request.POST.get(name, default),
                "choices": field.choices,
                "type": {"event_date": "date", "tickets": "url"}.get(name, "text"),
                "required": not field.blank,
            })

    if request.method == "POST" and not errors:
        ticked = set(request.POST.getlist("ids"))
        chosen = [p for p in products
                  if p["id"] in ticked and p["available"] and not p["done"]]
        owner = None
        if not chosen:
            errors.append("No entry: tick at least one product to publish.")
        elif model is ThriftItem:
            owner = ChefProfile.objects.filter(user=feed.user, status=Status.APPROVED).first()
            if not owner:
                errors.append("There's an issue: this business needs a verified seller profile first.")
        else:
            owner, _ = ModeBatch.objects.get_or_create(
                user=feed.user, section=f"Feed #{feed.pk}", amount=0,
                defaults={"verified": True})

        if not errors:
            extra = {f["name"]: f["value"].strip() for f in fields if f["value"].strip()}
            count = 0
            for p in chosen:
                try:
                    publish(feed, p, extra, owner)
                    p["done"] = True
                    count += 1
                except ValidationError as error:
                    errors.append(f"There's an issue with {p['name']}: {'; '.join(error.messages)}")
            if count:
                messages.success(request, f"{count} products published.")
            if not errors:
                return redirect("wangapi_profile")

    return render(request, "plan/feed_preview.html", {
        "feed": feed, "products": products, "fields": fields, "errors": errors,
        "sections": SECTION_NAMES.items()})
