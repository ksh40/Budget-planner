from django.db import models


class VisibleManager(models.Manager):
    def get_queryset(self):
        return super().get_queryset().filter(hidden=False)


class BusinessOwned(models.Model):
    batch = models.ForeignKey(
        "plan.ModeBatch", null=True, blank=True, editable=False,
        on_delete=models.CASCADE, related_name="%(app_label)s_%(class)s_posts")
    hidden = models.BooleanField(default=False, editable=False)
    feed = models.ForeignKey("plan.FeedSubmission", null=True, blank=True, editable=False,
                             on_delete=models.SET_NULL, related_name="+")
    feed_ref = models.CharField(max_length=40, blank=True, editable=False)

    all_objects = models.Manager()   
    objects = VisibleManager()       

    class Meta:
        abstract = True

    @property
    def unverified(self):
        return bool(self.batch and self.batch.amount and not self.batch.verified)
