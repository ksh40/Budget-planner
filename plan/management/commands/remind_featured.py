from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from notifications.services import notify
from plan.models import PaymentRequest


class Command(BaseCommand):
    help = "Remind users whose Featured plan ends within 3 days."

    def handle(self, *args, **options):
        now = timezone.now()
        featured = PaymentRequest.objects.filter(plan="featured", approved=True)
        due = featured.filter(reminded=False,
                              created_at__lte=now - timedelta(days=27),
                              created_at__gt=now - timedelta(days=30))
        for payment in due:
            renewed = featured.filter(user=payment.user,
                                      created_at__gt=payment.created_at).exists()
            if not renewed:
                ends = timezone.localtime(payment.created_at + timedelta(days=30))
                notify(payment.user,
                       f"Your Featured plan ends on {ends:%d %b}. Renew to keep it.")
            payment.reminded = True
            payment.save(update_fields=["reminded"])