from django.core.management.base import BaseCommand

from plan.feeds import SECTIONS, sync
from plan.models import FeedSubmission


class Command(BaseCommand):
    help = "Update products from approved feeds"

    def handle(self, *args, **options):
        for feed in FeedSubmission.objects.filter(approved=True, section__in=SECTIONS):
            try:
                hidden = sync(feed)
                self.stdout.write(f"Feed {feed.pk}: ok, {hidden} hidden")
            except Exception as error:  
                self.stderr.write(f"Feed {feed.pk}: {error}")
