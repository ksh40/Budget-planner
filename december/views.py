from datetime import date, timedelta
from urllib.parse import urlencode
 
from django.shortcuts import render
from django.utils import timezone
 
from eventful.models import Eventful
from plan.utils import get_budget
from wangapi.utils import attach_bookmarks
 
from .models import DecemberPost
 
WEEKDAYS = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]
 
 
def _fmt(d):
    return f"{d:%a} {d.day} {d:%b}"  
 
 
def _post_dates(post):
    if post.start_date and post.end_date and post.end_date != post.start_date:
        return f"{_fmt(post.start_date)} to {_fmt(post.end_date)}"
    d = post.start_date or post.end_date
    return _fmt(d) if d else ""
 
 
def _grid_bounds(year):
  
    first= date(year, 12, 1) 
    last =date(year + 1, 1, 1)
    start = first - timedelta(days=(first.weekday() + 1) % 7)  
    end = last + timedelta(days=(5 - last.weekday()) % 7)      
    return start, end
 
 
def december_home_view(request):
    amount, show_all = get_budget(request)
 
    category = request.GET.get("category", "")
    if category not in DecemberPost.Category.values:
        category = ""
 
    today = timezone.localdate()
    year = today.year
    grid_start, grid_end = _grid_bounds(year)
 
    results = []

    if category in ("", DecemberPost.Category.EVENTS):
        events = Eventful.objects.filter(
            event_date__range=(grid_start, grid_end),
            event_date__gte=today,
        )
        if not show_all:
            events = events.filter(price__lte=amount)
        for e in events:
            results.append({
                "pk": e.pk, "kind": e._meta.label_lower, "is_event": True,
                "name": e.name, "price": e.price, "place": e.location,
                "description": e.description, "one_time": e.one_time,
                "date_text": _fmt(e.event_date) if e.event_date else "",
                "start": e.event_date, "end": e.event_date,
                "image": e.image, "discount": "", "category_label": "Events",
                "instagram": e.instagram, "twitter": e.twitter,
                "tiktok": e.tiktok, "website": e.website, "tickets": e.tickets,
                "share_mode": "events", "share_type": "event",
                "change": amount - e.price,
            })
 
    posts = DecemberPost.objects.on_show(today)
    if category:
        posts = posts.filter(category=category)
    if not show_all:
        posts = posts.filter(price__lte=amount)
    for p in posts:
        start = p.start_date or p.end_date
        results.append({
            "pk": p.pk, "kind": p._meta.label_lower, "is_event": False,
            "name": p.name, "price": p.price, "place": p.location,
            "description": p.description, "one_time": False,
            "date_text": _post_dates(p),
            "start": start, "end": p.end_date or start,
            "image": p.image,
            "discount": p.discount_tag, "category_label": p.get_category_display(),
            "instagram": p.instagram, "twitter": p.twitter,
            "tiktok": p.tiktok, "website": p.website, "tickets": "",
            "share_mode": "december", "share_type": "post",
            "change": amount - p.price,
        })
 
    
    counts = {}
    for r in results:
        if r["start"] and r["end"]:
            d, stop = max(r["start"], grid_start), min(r["end"], grid_end)
            while d <= stop:
                counts[d] = counts.get(d, 0) + 1
                d += timedelta(days=1)
 
    selected = None
    try:
        picked = date.fromisoformat(request.GET.get("date", ""))
        if grid_start <= picked <= grid_end:
            selected = picked
    except ValueError:
        pass
    if selected:
        results = [r for r in results if r["start"] and r["start"] <= selected <= r["end"]]
 
    results.sort(key=lambda r: r["price"] if show_all else r["change"])
    attach_bookmarks(request.user, results)
 
    base = {}
    if amount > 0:
        base["amount"] = f"{amount.normalize():f}"
    if show_all:
        base["all"] = 1
 
    def qs(**extra):
        return "?" + urlencode({**base, **{k: v for k, v in extra.items() if v}})
 
    selected_iso = selected.isoformat() if selected else ""
    category_links = [{"label": "All", "url": qs(date=selected_iso), "active": not category}]
    for value, label in DecemberPost.Category.choices:
        category_links.append({
            "label": label,
            "url": qs(category=value, date=selected_iso),
            "active": category == value,
        })
 
    weeks, week, d = [], [], grid_start
    while d <= grid_end:
        n = counts.get(d, 0)
        week.append({
            "num": d.day,
            "in_dec": d.month == 12,
            "count": n,
            "selected": d == selected,
            "today": d == today,
            "url": qs(category=category, date=d.isoformat()) if n else "",
            "label": f"{d.day} {d:%B}, {n} {'post' if n == 1 else 'posts'}",
        })
        if len(week) == 7:
            weeks.append(week)
            week = []
        d += timedelta(days=1)
 
    return render(request, "december/home.html", {
        "amount": amount,
        "show_all": show_all,
        "category": category,
        "category_links": category_links,
        "results": results,
        "cal_title": f"December {year}",
        "weekdays": WEEKDAYS,
        "weeks": weeks,
        "selected": selected,
        "selected_label": _fmt(selected) if selected else "",
        "clear_url": qs(category=category),
    })