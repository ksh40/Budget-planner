from django.conf import settings
from django.db import models
from django.urls import reverse


class ProductLink(models.Model):
    """The real shop address behind a tracked link."""
    feed = models.ForeignKey("plan.FeedSubmission", on_delete=models.CASCADE, related_name="links")
    product = models.CharField(max_length=40)
    url = models.URLField(max_length=500)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["feed", "product"], name="one_product_link")]


class Click(models.Model):
    feed = models.ForeignKey("plan.FeedSubmission", on_delete=models.CASCADE, related_name="clicks")
    product = models.CharField(max_length=40)
    visitor = models.CharField(max_length=64)   # scrambled, no IP stored
    day = models.DateField()
    billable = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(
            fields=["feed", "product", "visitor", "day"], name="one_click_a_day")]


class Bill(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="click_bills")
    start = models.DateTimeField()
    end = models.DateTimeField()
    clicks = models.PositiveIntegerField()
    credit = models.PositiveIntegerField(default=0)   # deposit used
    amount = models.PositiveIntegerField()
    phone = models.CharField(max_length=20, blank=True)
    code = models.CharField(max_length=10, blank=True, null=True)
    paid = models.BooleanField(default=False)
    suspended = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user}: KSH {self.amount} ({'paid' if self.paid else 'unpaid'})"


def tracked_link(feed, product):
    ProductLink.objects.update_or_create(
        feed=feed, product=product["id"], defaults={"url": product["link"][:500]})
    return settings.SITE_URL.rstrip("/") + reverse("out", args=[feed.pk, product["id"]])


def is_suspended(user):
    return Bill.objects.filter(user=user, suspended=True, paid=False).exists()

class Seen(models.Model):
    event = models.CharField(max_length=5)
    kind = models.CharField(max_length=60)
    object_id = models.PositiveIntegerField()
    visitor = models.CharField(max_length=64)
    day = models.DateField()

    class Meta:
        constraints = [models.UniqueConstraint(
            fields=["event", "kind", "object_id", "visitor", "day"], name="seen_once_a_day")]
        indexes = [models.Index(fields=["kind", "object_id"])]

class HomeMode(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                                related_name="home_mode")
    label = models.CharField("Button name", max_length=20)
    enabled = models.BooleanField("Show on homepage", default=True)

    def __str__(self):
        return self.label