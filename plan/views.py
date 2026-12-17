from django.shortcuts import render
from decimal import Decimal, InvalidOperation
from django.shortcuts import get_object_or_404
from .models import Guide
from django.http import HttpResponse, JsonResponse
from django.templatetags.static import static

def home_view(request):
    raw_amount = request.GET.get('amount','')
    try:
        amount = Decimal(raw_amount)
    except(InvalidOperation, TypeError):
        amount = Decimal('0.00')
    context = {
        'amount': amount,
    }
        
    return render (request, 'plan/home.html', context)

def privacy_policy(request):
    return render(request, 'plan/privacy_policy.html')

def about_view(request):
    return render(request, 'plan/about.html')

from django.shortcuts import get_object_or_404

def guide_list(request):
    return render(request, 'plan/guide_list.html',
                  {'guides': Guide.objects.filter(published=True)})

def guide_detail(request, slug):
    guide = get_object_or_404(Guide, slug=slug, published=True)
    return render(request, 'plan/guide_detail.html', {'guide': guide})

def manifest_view(request):
    data = {
        "name": "UkoNaNgapi?",
        "short_name": "UkoNaNgapi",
        "description": "Plan your outing around your budget.",
        "start_url": "/",
        "scope": "/",
        "display": "standalone",
        "background_color": "#deb390",
        "theme_color": "#146002",
        "icons": [
            {"src": static("plan/icons/uko192.png"), "sizes": "192x192", "type": "image/png"},
            {"src": static("plan/icons/uko512.png"), "sizes": "512x512", "type": "image/png"},
            {"src": static("plan/icons/ukomask.png"), "sizes": "512x512",
             "type": "image/png", "purpose": "maskable"},
        ],
    }
    return JsonResponse(data, content_type="application/manifest+json")


def service_worker_view(request):
    js = (
        "self.addEventListener('install', () => self.skipWaiting());\n"
        "self.addEventListener('activate', e => e.waitUntil(self.clients.claim()));\n"
        "self.addEventListener('fetch', () => {});\n"
    )
    return HttpResponse(js, content_type="application/javascript")

def ads_txt_view(request):
    return HttpResponse(
        "google.com, pub-2301777891533477, DIRECT, f08c47fec0942fa0\n",
        content_type="text/plain",
    )