from datetime import timedelta

from django.core.management.base import BaseCommand
from django.urls import reverse
from django.utils import timezone

from notifications.services import notify
from plan.models import PaymentRequest


class Command(BaseCommand):
    help = "Remind Featured accounts 3 days before they end."

    def handle(self, *args, **options):
        now = timezone.now()
        due = PaymentRequest.objects.filter(
            plan="featured", approved=True, reminded=False,
            created_at__lte=now - timedelta(days=27),
            created_at__gt=now - timedelta(days=30))
        for payment in due:
            notify(payment.user,
                   "Featured ends in 3 days or less. Renew to keep your website connected.",
                   url=reverse("featured"))
            payment.reminded = True
            payment.save(update_fields=["reminded"])
        self.stdout.write("Reminders done.")