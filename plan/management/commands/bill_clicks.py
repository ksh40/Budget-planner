from django.core.management.base import BaseCommand
from django.utils import timezone

from plan.billing import GRACE, close_cycle, suspend
from plan.billing_models import Bill
from plan.models import FeedSubmission


class Command(BaseCommand):
    help = "Create 30-day click bills and hide products for overdue ones."

    def add_arguments(self, parser):
        parser.add_argument("--now", action="store_true", help="Testing: bill immediately")
        parser.add_argument("--overdue", action="store_true", help="Testing: skip the 7 days")

    def handle(self, *args, **options):
        now = timezone.now()
        feeds = FeedSubmission.objects.filter(approved=True).select_related("user")
        for user in {f.user for f in feeds}:
            close_cycle(user, now, force=options["now"])
        unpaid = Bill.objects.filter(paid=False, suspended=False, amount__gt=0)
        for bill in unpaid:
            late = options["overdue"] or bill.created_at < now - GRACE
            if late and not bill.code:
                suspend(bill)
        self.stdout.write("Billing done.")