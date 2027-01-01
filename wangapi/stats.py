import json
from datetime import timedelta
from urllib.parse import urlparse

from django.contrib.auth.decorators import user_passes_test
from django.db.models import Count, Q
from django.http import HttpResponse
from django.shortcuts import render
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from plan.billing_models import Click

from accounts.models import User
from activities.models import Activity
from eventful.models import Eventful
from events.models import Event
from food.models import Item, PrivateChef
from plan.models import ModeBatch, PaymentRequest, FeedSubmission   
from punguza.models import Joint, Punguza
from recipes.models import ChefProfile, Recipe, Status
from students.models import Students
from thrift.models import BulkBatch, ThriftItem
from plan.billing_models import Bill

from .models import Bookmark, Track
from .utils import get_model_for


MODES = {
    "food": "Food & Drinks", "activities": "Activities", "eventful": "Events",
    "events": "Events", "punguza": "Nitapunguza", "students": "Student offers",
    "recipes": "Recipes", "thrift": "Thrifting & Others", "december": "December",
}


@csrf_exempt
@require_POST
def track(request):
    origin = request.headers.get("Origin", "")
    if urlparse(origin).netloc != request.get_host() or request.user.is_staff:
        return HttpResponse(status=204)
    try:
        data = json.loads(request.body[:2000])
        mode = MODES.get(str(data.get("mode")))
        kind = data.get("kind")
        if mode and kind in ("view", "out"):
            amount = int(float(data.get("amount") or 0))
            Track.objects.create(
                kind=kind, mode=mode,
                amount=min(max(amount, 0), 10**7),
                empty=bool(data.get("empty")),
                label=str(data.get("label", ""))[:150],
                link=str(data.get("link", ""))[:30])
    except (ValueError, TypeError, AttributeError, OverflowError):
        pass
    return HttpResponse(status=204)


def bars(pairs):
    top = max((n for _, n in pairs), default=0) or 1
    return [(name, n, n * 100 // top) for name, n in pairs]


def top_saves():
    posts, events = [], []
    rows = (Bookmark.objects.order_by().values("kind", "object_id")
            .annotate(n=Count("id")).order_by("-n"))
    for row in rows.iterator():
        model = get_model_for(row["kind"])
        is_event = model in (Eventful, Event)
        if len(posts) >= 10 and (not is_event or len(events) >= 10):
            continue
        obj = model._default_manager.filter(pk=row["object_id"]).first() if model else None
        if not obj:
            continue
        name = getattr(obj, "name", None) or getattr(obj, "title", None) or str(obj)
        if len(posts) < 10:
            posts.append((name, row["n"]))
        if is_event and len(events) < 10:
            events.append((name, row["n"]))
    return bars(posts), bars(events)


def payments():
    confirmed, waiting = [], 0
    for p in PaymentRequest.objects.all():
        amount = 2000 if p.plan == "featured" else 20
        if p.approved:
            label = "Featured" if p.plan == "featured" else "Posts"
            confirmed.append((p.created_at, label, amount))
        else:
            waiting += amount
    for model in (ModeBatch, BulkBatch):
        for b in model.objects.filter(amount__gt=0):
            if b.verified:
                confirmed.append((b.created_at, "Posts", b.amount))
            elif not b.rejected:
                waiting += b.amount
    for f in FeedSubmission.objects.filter(code__isnull=False):
        if f.approved:
            confirmed.append((f.created_at, "Deposits", 80))
        else:
            waiting += 80
    for b in Bill.objects.filter(amount__gt=0):
           if b.paid:
               confirmed.append((b.created_at, "Clicks", b.amount))
           elif b.code:
               waiting += b.amount
    total, months, split = 0, {}, {"Featured": 0, "Posts": 0, "Deposits": 0, "Clicks": 0}
    for when, label, amount in sorted(confirmed, key=lambda r: r[0]):
        total += amount
        split[label] += amount
        months[timezone.localtime(when).strftime("%b %Y")] = total
    return {"total": total, "waiting": waiting, "featured": split["Featured"],
            "posts": split["Posts"], "deposits": split["Deposits"],"months": bars(list(months.items()))}


def posters():
    chefs = ChefProfile.objects.all()
    approved = set(chefs.filter(status=Status.APPROVED).values_list("user_id", flat=True))
    month_ago = timezone.now() - timedelta(days=30)
    featured = set(PaymentRequest.objects.filter(
        plan="featured", approved=True, created_at__gte=month_ago)
        .values_list("user_id", flat=True))
    paid = set(PaymentRequest.objects.filter(plan="partner", approved=True)
               .values_list("user_id", flat=True))
    paid |= set(ModeBatch.objects.filter(verified=True, amount__gt=0)
                .values_list("user_id", flat=True))
    paid |= set(BulkBatch.objects.filter(verified=True, amount__gt=0)
                .values_list("seller__user_id", flat=True))
    partner = paid - featured
    waiting = chefs.filter(status=Status.PENDING).select_related("user")
    return {
        "registered": chefs.count(),
        "verified": len(approved),
        "free": len(approved - featured - partner),
        "partner": len(partner),
        "featured": len(featured),
        "waiting": list(waiting),
    }

def business_clicks():
    rows = []
    users = User.objects.filter(feedsubmission__clicks__isnull=False).distinct()
    for user in users:
        clicks = Click.objects.filter(feed__user=user)
        last = Bill.objects.filter(user=user).order_by("-end").first()
        first = (FeedSubmission.objects.filter(user=user, approved=True)
                 .order_by("created_at").first())
        start = last.end if last else (first.created_at if first else None)
        period = clicks.filter(created_at__gte=start) if start else clicks
        rows.append({
            "name": user.username,
            "period": period.count(),
            "ends": start + timedelta(days=30) if start else None,
            "total": clicks.count(),
        })
    return sorted(rows, key=lambda r: -r["total"])

@user_passes_test(lambda u: u.is_authenticated and u.is_staff, login_url="wangapi_login")
def analytics_view(request):
    days = request.GET.get("days", "30")
    days = days if days in ("7", "30", "all") else "30"
    seen = Track.objects.all()
    accounts = User.objects.all()
    if days != "all":
        since = timezone.now() - timedelta(days=int(days))
        seen = seen.filter(created__gte=since)
        accounts = accounts.filter(date_joined__gte=since)

    sections = [
        ("Food & Drinks", Item.objects.count()),
        ("Private chefs", PrivateChef.objects.count()),
        ("Activities", Activity.objects.count()),
        ("Events", Eventful.objects.count()
            + Event.objects.filter(status="approved").count()),
        ("Nitapunguza: stores", Punguza.objects.count()),
        ("Nitapunguza: joints", Joint.objects.count()),
        ("Student offers", Students.objects.count()),
        ("Recipes", Recipe.objects.live().count()),
        ("Thrifting & Others", ThriftItem.objects.live().count()),
    ]
    views = seen.filter(kind="view").order_by()
    outs = seen.filter(kind="out").order_by()

    ranges = [("Under KSH 200", 1, 199), ("KSH 200 to 499", 200, 499),
              ("KSH 500 to 999", 500, 999), ("KSH 1,000 and up", 1000, 10**7)]
    budgets = [(n, views.filter(amount__range=(lo, hi)).count()) for n, lo, hi in ranges]
    empties = (views.filter(empty=True, amount__gt=0).values("mode", "amount")
               .annotate(n=Count("id")).order_by("-n")[:10])
    top_out = (outs.values("label", "mode")
               .annotate(n=Count("id")).order_by("-n")[:10])
    modes = views.values_list("mode").annotate(n=Count("id")).order_by("-n")
    saved_posts, saved_events = top_saves()
    

    return render(request, "wangapi/analytics.html", {
        "days": days,
        "accounts_total": User.objects.count(),
        "new_accounts": accounts.count(),
        "posts_total": sum(n for _, n in sections),
        "saves_total": Bookmark.objects.count(),
        "clicks_out": outs.count(),
        "sections": bars(sorted(sections, key=lambda s: -s[1])),
        "modes": bars(list(modes)),
        "budgets": bars(budgets),
        "empties": bars([(f"{e['mode']} at KSH {e['amount']}", e["n"]) for e in empties]),
                "top_out": bars([(f"{o['label']} ({o['mode']})", o["n"]) for o in top_out]),
        "saved_posts": saved_posts,
        "saved_events": saved_events,
        "money": payments(),
        "posters": posters(),
        "business_clicks": business_clicks(),
    })