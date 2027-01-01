from django.contrib.admin.views.decorators import staff_member_required
from django.contrib import messages
from django.db.models import Q
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone

from activities.models import Activity
from eventful.models import Eventful
from food.models import Item, Bundle, PrivateChef
from punguza.models import Punguza, Joint
from students.models import Students
from thrift.models import ThriftItem
from .models import BannerPick

MAX_PICKS = 10


def sources():
    def ok(model):
        return model.objects.exclude(batch__rejected=True)
    events = ok(Eventful).filter(Q(one_time=False) | Q(event_date__isnull=True)
                                 | Q(event_date__gte=timezone.localdate()))
    return [
        (ok(Item), "food_home", ""), (Bundle.objects.all(), "food_home", ""),
        (ok(PrivateChef), "food_home", "type=chef&"),
        (ok(Activity), "activities_home", ""), (events, "eventful_home", ""),
        (ok(Punguza), "punguza_home", ""), (ok(Joint), "punguza_home", "type=joints&"),
        (ok(Students), "students_home", ""),
        (ThriftItem.objects.live().prefetch_related("photos"), "thrift:list", ""),
    ]


def card(obj, url_name, query):
    kind = obj._meta.label_lower
    image = getattr(obj, "image", None)
    if kind == "thrift.thriftitem":
        photo = next(iter(obj.photos.all()), None)
        image = photo.image if photo else None
    price = getattr(obj, "price_display", None) or f"KSH {getattr(obj, 'price', '')}"
    return {
        "key": f"{kind}:{obj.pk}",
        "name": getattr(obj, "name", None) or getattr(obj, "title", ""),
        "price": price,
        "place": getattr(obj, "place", "") or getattr(obj, "location", ""),
        "image": image.url if image else "",
        "url": f"{reverse(url_name)}?{query}all=1#post-{kind}-{obj.pk}",
    }


def banner_cards():
    keys = set(BannerPick.objects.values_list("key", flat=True))
    cards = []
    for queryset, url_name, query in sources():
        label = queryset.model._meta.label_lower
        ids = [k.split(":")[1] for k in keys if k.split(":")[0] == label]
        if ids:
            cards += [card(o, url_name, query) for o in queryset.filter(pk__in=ids)]
    return cards


@staff_member_required
def pick_banner(request):
    if request.method == "POST":
        keys = request.POST.getlist("pick")
        if len(keys) > MAX_PICKS:
            messages.error(request, f"Pick up to {MAX_PICKS}.")
        else:
            BannerPick.objects.all().delete()
            BannerPick.objects.bulk_create([BannerPick(key=k) for k in keys])
            messages.success(request, "Banner saved.")
        return redirect("pick_banner")
    cards = [card(o, u, q) for qs, u, q in sources() for o in qs.order_by("-pk")[:30]]
    picked = set(BannerPick.objects.values_list("key", flat=True))
    cards.sort(key=lambda c: c["key"] not in picked)
    return render(request, "plan/pick_banner.html", {"cards": cards, "picked": picked})