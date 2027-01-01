from django.db.models import F, Q
from django.shortcuts import render
from .models import Item, Bundle, PrivateChef
from plan.utils import get_budget
from wangapi.utils import attach_bookmarks, decorate_objects


def food_home_view(request):
    amount, show_all = get_budget(request)
    tab = 'chef' if request.GET.get('type') == 'chef' else 'eat'

    if tab == 'chef':
        chefs = PrivateChef.objects.exclude(batch__rejected=True)
        if show_all:
            pass
        elif amount > 0:
            
            chefs = chefs.filter(Q(price_min__isnull=True) | Q(price_min__lte=amount))
        else:
            chefs = chefs.none()
        chefs = chefs.order_by(F('price_min').asc(nulls_last=True), 'name')
        chefs = decorate_objects(request.user, chefs)
        return render(request, 'food/home.html', {
            'amount': amount, 'show_all': show_all, 'tab': tab, 'chefs': chefs,
        })

    if show_all:
        items, bundles = Item.objects.exclude(batch__rejected=True), Bundle.objects.all()
    elif amount > 0:
        items = Item.objects.filter(price__lte=amount).exclude(batch__rejected=True)
        bundles = Bundle.objects.filter(price__lte=amount)
    else:
        items, bundles = Item.objects.none(), Bundle.objects.none()

    results = []
    for item in items:
        results.append({'pk': item.pk,
                        'kind': item._meta.label_lower,
                        'type': 'item',
                        'name': item.name,
                        'price': item.price,
                        'place': item.place,
                        'description': item.description,
                        'image': item.image,
                        'instagram': item.instagram,
                        'twitter': item.twitter,
                        'tiktok': item.tiktok,
                        'website': item.website,
                        'change': amount - item.price})

    for bundle in bundles:
        results.append({'pk': bundle.pk,
                        'kind': bundle._meta.label_lower,
                        'type': 'bundle',
                        'name': bundle.title,
                        'price': bundle.price,
                        'description': bundle.description,
                        'place': '',
                        'image': bundle.image,
                        'change': amount - bundle.price})

    results.sort(key=lambda r: r['price'] if show_all else r['change'])
    attach_bookmarks(request.user, results)

    return render(request, 'food/home.html', {
        'amount': amount, 'show_all': show_all, 'results': results, 'tab': tab,
    })