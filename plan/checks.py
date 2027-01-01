from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.db import transaction
from django.shortcuts import redirect, render

from recipes.models import Status
from thrift.models import BulkBatch, ThriftAllowance
from django.urls import reverse
from notifications.services import notify
from .massposting import SECTIONS
from .models import ModeBatch, PaymentRequest, FeedSubmission, IntegrationBooking
from .billing import confirm
from .billing_models import Bill



@staff_member_required
def payment_check(request):
    if request.method == "POST":
        kind, pk = request.POST.get("kind"), request.POST.get("pk")
        ok = request.POST.get("action") == "confirm"
        with transaction.atomic():
            if kind == "mode":
                batch = ModeBatch.objects.select_for_update().filter(pk=pk, verified=False).first()
                if batch:
                    for _, model, _cols in SECTIONS.values():
                        model.all_objects.filter(batch=batch).update(hidden=not ok)
                    batch.verified, batch.rejected = ok, not ok
                    batch.save()
            elif kind == "thrift":
                batch = BulkBatch.objects.select_for_update().filter(pk=pk, verified=False).first()
                if batch:
                    if ok:
                        allowance, _ = ThriftAllowance.objects.get_or_create(seller=batch.seller)
                        allowance.extra_slots += batch.paid_posts
                        allowance.save()
                        batch.items.update(status=Status.APPROVED, moderator_note="")
                    else:
                        batch.items.update(status=Status.REJECTED,
                                           moderator_note="Payment not confirmed.")
                    batch.verified, batch.rejected = ok, not ok
                    batch.save()
            elif kind == "booking" and ok:
                booking = IntegrationBooking.objects.filter(pk=pk, approved=False).first()
                if booking:
                    booking.approved = True
                    booking.save(update_fields=["approved"])
                    page = "featured" if booking.plan == "featured" else "feed"
                    notify(booking.user, "Your booking is approved. Tap to continue.",
                           url=reverse(page))
            elif kind == "plan" and ok:
                payment = PaymentRequest.objects.filter(pk=pk, approved=False).first()
                if payment:
                    payment.approved = True
                    payment.save(update_fields=["approved"])
                    notify(payment.user, "Featured is now active. Open + Post, then Featured.",
                           url=reverse("post_one"))
            elif kind == "feed" and ok:
                sub = FeedSubmission.objects.filter(pk=pk, approved=False).first()
                if sub:
                    sub.approved = True
                    sub.save(update_fields=["approved"])
                    notify(sub.user, "Your feed is approved. Tap to choose products.",
                           url=reverse("integration"))
            elif kind == "bill" and ok:
                bill = Bill.objects.filter(pk=pk, paid=False).first()
                if bill:
                    confirm(bill)
        messages.success(request, "Saved.")
        return redirect("payment_check")

    rows = []
    for b in ModeBatch.objects.filter(verified=False, amount__gt=0).select_related("user"):
        rows.append(("mode", b.pk, b.user.username, b.phone, b.amount, b.code, b.section, b.rejected))
    for b in BulkBatch.objects.filter(verified=False).select_related("seller__user"):
        rows.append(("thrift", b.pk, b.seller.user.username, b.phone, b.amount, b.code,
                     "Thrift mass post", b.rejected))
    for p in PaymentRequest.objects.filter(approved=False).select_related("user"):
        amount = 2000 if p.plan == "featured" else 20
        rows.append(("plan", p.pk, p.user.username, p.phone, amount, p.code,
                     p.get_plan_display(), False))
    for f in (FeedSubmission.objects.filter(approved=False, code__isnull=False)
              .select_related("user")):
        rows.append(("feed", f.pk, f.user.username, f.phone, 80, f.code,
                     f"Partner feed: {f.link}", False))
    for b in Bill.objects.filter(paid=False, amount__gt=0, code__isnull=False).exclude(code=""):
          rows.append(("bill", b.pk, b.user.username, b.phone, b.amount, b.code,
                       f"Click bill: {b.clicks} clicks", False))
    bookings = IntegrationBooking.objects.filter(approved=False).select_related("user")
    return render(request, "plan/payment_check.html", {"rows": rows, "bookings": bookings})