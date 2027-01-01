import re
from datetime import timedelta

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.crypto import salted_hmac
from django.views.decorators.cache import never_cache

from notifications.services import notify, notify_staff
from recipes.models import Status
from thrift.models import ThriftItem

from .billing_models import Bill, Click, ProductLink
from .featured import is_featured
from .feeds import SECTIONS, sync
from .forms import PaymentForm
from .models import FeedSubmission

RATE, CAP, DEPOSIT = 20, 2000, 80
CYCLE, GRACE = timedelta(days=30), timedelta(days=7)
UNPAID = "Bill unpaid"
BOTS = re.compile(r"bot|crawl|spider|preview|facebookexternalhit|curl|wget|python", re.I)


@never_cache
def out(request, feed_pk, product):
    link = get_object_or_404(ProductLink, feed_id=feed_pk, product=product)
    owner = link.feed.user
    agent = request.META.get("HTTP_USER_AGENT", "")
    user = request.user
    skip = (request.method != "GET" or not agent or BOTS.search(agent)
            or user.is_staff or user == owner)
    if not skip:
        ip = (request.META.get("HTTP_CF_CONNECTING_IP")
              or request.META.get("HTTP_X_FORWARDED_FOR", "").split(",")[-1].strip()
              or request.META.get("REMOTE_ADDR", ""))
        Click.objects.get_or_create(
            feed=link.feed, product=product, day=timezone.localdate(),
            visitor=salted_hmac("click", f"{ip}|{agent}").hexdigest()[:64],
            defaults={"billable": bool(link.feed.code) and not is_featured(owner)})
    return redirect(link.url)


class BillForm(PaymentForm):
    class Meta:
        model = Bill
        fields = ["phone", "code"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["phone"].required = True
        self.fields["code"].required = True


@login_required(login_url="wangapi_login")
def bill_pay(request):
    from .views import PAY_NUMBER
    bill = (Bill.objects.filter(user=request.user, paid=False, amount__gt=0)
            .order_by("start").first())
    form = None
    if bill and not bill.code:
        form = BillForm(request.POST or None, instance=bill)
        if request.method == "POST" and form.is_valid():
            form.save()
            notify_staff(f"{request.user.username} says they paid a click bill of KSH {bill.amount}.",
                         reverse("payment_check"))
            messages.success(request, "Received. We will confirm it soon.")
            return redirect("bill_pay")
    return render(request, "plan/bill.html", {"bill": bill, "form": form, "number": PAY_NUMBER})


def close_cycle(user, now, force=False):
    
    last = Bill.objects.filter(user=user).order_by("-end").first()
    feeds = FeedSubmission.objects.filter(user=user, approved=True)
    start = last.end if last else feeds.order_by("created_at").first().created_at
    if not force and now < start + CYCLE:
        return
    end = now if force else start + CYCLE
    clicks = Click.objects.filter(feed__user=user, billable=True,
                                  created_at__gte=start, created_at__lt=end).count()
    gross = min(clicks * RATE, CAP)
    bill = Bill.objects.create(user=user, start=start, end=end, clicks=clicks,
                               amount=gross, paid=gross == 0)
    if bill.amount:
        notify(user, f"Your clicking bill is KSH {bill.amount}. Tap to pay within 7 days. #UkoNaNgapi",
               url=reverse("bill_pay"))


def suspend(bill):
    for key, (model, _) in SECTIONS.items():
        if model is ThriftItem:
            model.objects.filter(feed__user=bill.user, status=Status.APPROVED).update(
                status=Status.REJECTED, moderator_note=UNPAID)
        else:
            model.all_objects.filter(feed__user=bill.user).update(hidden=True)
    bill.suspended = True
    bill.save(update_fields=["suspended"])
    notify(bill.user, "Your imported products are hidden until your bill is paid. #UkoNaDeni",
           url=reverse("bill_pay"))


def confirm(bill):
    was_suspended = bill.suspended
    bill.paid, bill.suspended = True, False
    bill.save(update_fields=["paid", "suspended"])
    notify(bill.user, "Your click bill payment is confirmed.")
    if not was_suspended or Bill.objects.filter(user=bill.user, suspended=True, paid=False).exists():
        return
    for model, _ in SECTIONS.values():
        if model is ThriftItem:
            model.objects.filter(feed__user=bill.user, moderator_note=UNPAID).update(
                status=Status.APPROVED, moderator_note="")
        else:
            model.all_objects.filter(feed__user=bill.user).update(hidden=False)
    for feed in FeedSubmission.objects.filter(user=bill.user, approved=True):
        try:
            sync(feed)   
        except (OSError, ValueError, KeyError, TypeError):
            pass
