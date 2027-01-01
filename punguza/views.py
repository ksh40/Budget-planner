from django.shortcuts import render

from plan.utils import get_budget
from wangapi.utils import attach_bookmarks
from .models import Joint, Punguza

OPTIONAL = ('description', 'instagram', 'twitter', 'tiktok', 'website')

def _optional(obj):
    return {field: getattr(obj, field, '') or '' for field in OPTIONAL}


def punguza_home_view(request):
    amount, show_all = get_budget(request)
    tab = 'joints' if request.GET.get('type') == 'joints' else 'deals'

    if tab == 'joints':
        joints = Joint.objects.exclude(batch__rejected=True)
        if not show_all:
            joints = joints.filter(price__lte=amount)
        results = [{
            'pk': j.pk,
            'kind': j._meta.label_lower,
            'name': j.name,
            'price': j.price,
            'place': j.location,
            'image': j.image,
            'tag': j.tag,
            'tag_label': j.get_tag_display() if j.tag else '',
            'happy_from': j.happy_from,
            'happy_to': j.happy_to,
            'change': amount - j.price,
            **_optional(j),
        } for j in joints]
    else:
        punguza = Punguza.objects.exclude(batch__rejected=True)
        if not show_all:
            punguza = punguza.filter(price__lte=amount)
        results = [{
            'pk': p.pk,
            'kind': p._meta.label_lower,
            'name': p.name,
            'price': p.price,
            'place': p.place,
            'image': p.image,
            'change': amount - p.price,
            **_optional(p),
        } for p in punguza]

    results.sort(key=lambda r: r['price'] if show_all else r['change'])
    attach_bookmarks(request.user, results)

    return render(request, 'punguza/home.html', {
        'amount': amount, 'show_all': show_all, 'results': results, 'tab': tab,
    })