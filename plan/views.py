from django.shortcuts import render, redirect
from decimal import Decimal, InvalidOperation
from django.shortcuts import get_object_or_404
from .models import Guide, PaymentRequest, IntegrationBooking, FeedSubmission
from django.http import HttpResponse, JsonResponse, Http404
from django.templatetags.static import static
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.urls import reverse
from notifications.services import notify, notify_staff
from .forms import BookingForm, FeaturedForm, FeedForm
from .banner import banner_cards
from .featured import is_featured
from .homemode import home_modes

def home_view(request):
    raw_amount = request.GET.get('amount', '')
    try:
        amount = Decimal(raw_amount)
    except (InvalidOperation, TypeError):
        amount = Decimal('0.00')
    context = {'amount': amount, 'banner': banner_cards(), 'modes': home_modes()}
    return render(request, 'plan/home.html', context)
        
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

def packages(request):
    return render(request, "plan/packages.html")


PAY_NUMBER = "0185393444"
PRICES = {"partner": 80, "featured": 2000}



@login_required(login_url="wangapi_login")
def book_integration(request):
    form = BookingForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        booking = form.save(commit=False)
        booking.user = request.user
        booking.plan = "featured" if request.GET.get("plan") == "featured" else "partner"
        booking.save()
        text = "Booking received. We will contact you soon."
        notify(request.user, text)
        notify_staff(
            f"Website integration booking from {booking.business}.",
            reverse("admin:plan_integrationbooking_change", args=[booking.pk]),
        )
        messages.success(request, text)
        return redirect("packages")
    return render(request, "plan/book.html", {"form": form})

@login_required(login_url="wangapi_login")
def featured(request):
    if not IntegrationBooking.objects.filter(user=request.user, plan="featured", approved=True).exists():
        return redirect(reverse("book_integration") + "?plan=featured")
    form = FeaturedForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        payment = form.save(commit=False)
        payment.user = request.user
        payment.plan = "featured"
        payment.save()
        notify_staff(
            f"{request.user.username}, {payment.phone} says they paid KSH 2000 for Featured. "
            f"Code {payment.code}.",
            reverse("admin:plan_paymentrequest_change", args=[payment.pk]))
        text = "It has been received and will be granted access soon."
        notify(request.user, text)
        messages.success(request, text)
        return redirect("wangapi_profile")
    return render(request, "plan/featured.html", {"form": form, "number": PAY_NUMBER,"amount": PRICES["featured"]})


@login_required(login_url="wangapi_login")
def integration(request):
    featured = is_featured(request.user)
    plan = "featured" if featured else "partner"
    bookings = IntegrationBooking.objects.filter(user=request.user, plan=plan)

    if not bookings.filter(approved=True).exists():
        if bookings.exists():
            messages.info(request, "Your booking is waiting for approval.")
            return redirect("packages")
        return redirect(reverse("book_integration") + f"?plan={plan}")

    latest = FeedSubmission.objects.filter(user=request.user).order_by("-pk").first()
    if latest and (featured or latest.code):
        if latest.approved:
            return redirect("feed_preview", pk=latest.pk)
        if not featured:
            messages.info(request, "Your payment is waiting to be confirmed.")
            return redirect("packages")
    return redirect("feed") 

@login_required(login_url="wangapi_login")
def feed(request):
    featured = is_featured(request.user)

    plan = "featured" if featured else "partner"
    if not IntegrationBooking.objects.filter(
            user=request.user, plan=plan, approved=True).exists():
        return redirect("integration")
    
    form = FeedForm(request.POST or None, free=featured)

    if request.method == "POST" and form.is_valid():
        item = form.save(commit=False)
        item.user = request.user
        if featured:
            item.code = None
            item.approved = True
        item.save()

        payment = "Featured, no payment" if featured else f"{item.phone}, code {item.code}"
        notify_staff(
            f"Feed from {request.user.username}: {item.link} ({payment})",
            reverse("admin:plan_feedsubmission_change", args=[item.pk]),
        )

        if featured:
            return redirect("feed_preview", pk=item.pk)
        messages.success(request, "Feed link and payment submitted for approval.")
        return redirect("packages")

    return render(request, "plan/feed.html", {
        "form": form,
        "featured": featured,
        "number": PAY_NUMBER,
        "amount": PRICES["partner"],
    })