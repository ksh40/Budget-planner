from datetime import timedelta

from django.db.models import Q

from .billing_models import Bill, Click
from .featured import is_featured
from .massposting import SECTIONS
from .models import FeedSubmission
from .post_stats import section_stats, top_bookmarked
from recipes.models import Recipe
from thrift.models import ThriftItem
LABELS = {"Item": "Food & Drinks", "PrivateChef": "Private chefs", "Activity": "Activities",
          "Eventful": "Events", "Punguza": "Nitapunguza: stores",
          "Joint": "Nitapunguza: joints", "Students": "Student offers"}


def profile_extras(owner, viewer):
    groups = []
    for key, (_, model, _cols) in SECTIONS.items():
        items = list(model.objects.filter(Q(batch__user=owner) | Q(feed__user=owner)))
        for item in items:
            item.section_key = key
        if items:
            groups.append((LABELS.get(model.__name__, key.title()), items))
    data = {"groups": groups, "posts_count": sum(len(i) for _, i in groups), "dash": None}
    if viewer != owner:
        return data

    clicks = Click.objects.filter(feed__user=owner)
    last = Bill.objects.filter(user=owner).order_by("-end").first()
    first = FeedSubmission.objects.filter(user=owner, approved=True).order_by("created_at").first()
    start = last.end if last else (first.created_at if first else None)
    data["dash"] = {
        "period": clicks.filter(created_at__gte=start).count() if start else 0,
        "total": clicks.count(),
        "ends": start + timedelta(days=30) if start else None,
        "featured": is_featured(owner),
        "bill": Bill.objects.filter(user=owner, paid=False, amount__gt=0).order_by("start").first(),
        "sections": section_stats(owner),
    }
    d = data["dash"]
    d["overall"] = sum(s["click"] for s in d["sections"])
    d["live"] = (data["posts_count"]
                 + Recipe.objects.live().filter(chef__user=owner).count()
                 + ThriftItem.objects.live().filter(seller__user=owner).count())
    if d["bill"]:
        d["current"] = d["bill"].amount
    elif d["featured"] or not start:
        d["current"] = 0
    else:
        billable = clicks.filter(billable=True, created_at__gte=start).count()
        d["current"] = min(billable * 20, 2000)
        d["show_bill"] = bool(d["bill"] or (first and not d["featured"]))
        d["views"] = sum(s["view"] for s in d["sections"])
        d["saved_total"] = sum(s["saves"] for s in d["sections"])
        d["top_saved"] = top_bookmarked(owner)
    return data
