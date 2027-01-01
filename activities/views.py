from plan.utils import get_budget
from django.shortcuts import render
from .models import Activity
from wangapi.utils import attach_bookmarks

def activities_home_view(request):
    amount, show_all = get_budget(request)
    activities = Activity.objects.exclude(batch__rejected=True)
    if not show_all:
        activities = activities.filter(price__lte=amount)
    results = [{'pk': a.pk,
                'kind': a._meta.label_lower,
                'name': a.name, 
                'price': a.price, 
                'place': a.location,
                'description': a.description,
                'image': a.image, 
                'instagram':a.instagram,
                'twitter':a.twitter,
                'tiktok':a.tiktok,
                'website':a.website,
                'change': amount - a.price} for a in activities]
    results.sort(key=lambda r: r['price'] if show_all else r['change'])
    attach_bookmarks(request.user, results)

    return render(request, 'activities/home.html', {
        'amount': amount, 'show_all': show_all, 'results': results,
    })
    