import json

from django.db import models
from django.db.models import Count
from django.http import HttpResponse
from django.utils import timezone
from django.utils.crypto import salted_hmac
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from .billing_models import Seen


def owner_id(obj):
    for path in (("batch", "user_id"), ("feed", "user_id"), ("seller", "user_id"), ("chef", "user_id")):
        parent = getattr(obj, path[0], None)
        if parent is not None:
            return getattr(parent, path[1])
    return None


@csrf_exempt
@require_POST
def seen(request):
    from wangapi.utils import get_model_for
    agent = request.META.get("HTTP_USER_AGENT", "")
    if request.user.is_staff or not agent or "bot" in agent.lower():
        return HttpResponse(status=204)
    try:
        data = json.loads(request.body)
        event, posts = data["event"], data["posts"][:30]
        if event not in ("view", "click"):
            raise ValueError
    except (ValueError, KeyError, TypeError):
        return HttpResponse(status=400)
    ip = (request.META.get("HTTP_CF_CONNECTING_IP")
          or request.META.get("HTTP_X_FORWARDED_FOR", "").split(",")[-1].strip()
          or request.META.get("REMOTE_ADDR", ""))
    visitor = salted_hmac("seen", f"{ip}|{agent}").hexdigest()[:64]
    for post in posts:
        try:
            kind, pk = str(post[0])[:60], int(post[1])
        except (ValueError, TypeError, IndexError):
            continue
        model = get_model_for(kind)
        obj = model._default_manager.filter(pk=pk).first() if model and pk > 0 else None
        if obj and owner_id(obj) != request.user.pk:
            Seen.objects.get_or_create(event=event, kind=kind, object_id=pk,
                                       visitor=visitor, day=timezone.localdate())
    return HttpResponse(status=204)


def section_stats(owner):
    from recipes.models import Recipe
    from thrift.models import ThriftItem
    from wangapi.models import Bookmark
    from wangapi.utils import get_model_for
    from .dashboard import LABELS
    from .massposting import SECTIONS
    mine = {}
    for _, model, _cols in SECTIONS.values():
        ids = set(model.objects.filter(models.Q(batch__user=owner) | models.Q(feed__user=owner))
                  .values_list("pk", flat=True))
        mine[model] = (LABELS.get(model.__name__, model.__name__), ids)
    mine[Recipe] = ("Recipes", set(Recipe.objects.filter(chef__user=owner).values_list("pk", flat=True)))
    mine[ThriftItem] = ("Thrift", set(ThriftItem.objects.filter(seller__user=owner).values_list("pk", flat=True)))

    rows = {m: {"label": label, "posts": len(ids), "view": 0, "click": 0, "saves": 0}
            for m, (label, ids) in mine.items() if ids}

    for source, field in ((Seen, None), (Bookmark, "saves")):
        for kind in source.objects.order_by().values_list("kind", flat=True).distinct():
            model = get_model_for(kind)
            if model not in rows:
                continue
            found = source.objects.filter(kind=kind, object_id__in=mine[model][1])
            if field:
                rows[model][field] += found.count()
            else:
                for r in found.values("event").annotate(n=Count("id")):
                    rows[model][r["event"]] += r["n"]
    return list(rows.values())

def top_bookmarked(owner, limit=5):
    from recipes.models import Recipe
    from thrift.models import ThriftItem
    from wangapi.models import Bookmark
    from wangapi.utils import get_model_for
    from .massposting import SECTIONS

    mine = {m: models.Q(batch__user=owner) | models.Q(feed__user=owner)
            for _, m, _cols in SECTIONS.values()}
    mine[Recipe] = models.Q(chef__user=owner)
    mine[ThriftItem] = models.Q(seller__user=owner)

    rows = []
    for kind in Bookmark.objects.order_by().values_list("kind", flat=True).distinct():
        model = get_model_for(kind)
        if model not in mine:
            continue
        posts = {p.pk: p for p in model._default_manager.filter(mine[model])}
        counts = (Bookmark.objects.filter(kind=kind, object_id__in=posts)
                  .order_by().values("object_id").annotate(n=Count("id")))
        for c in counts:
            post = posts[c["object_id"]]
            name = getattr(post, "name", None) or getattr(post, "title", str(post))
            rows.append((name, c["n"]))
    return sorted(rows, key=lambda r: -r[1])[:limit]