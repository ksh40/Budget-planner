from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone
from urllib.parse import urlparse

from django.core.validators import URLValidator
from notifications.models import Notification
from notifications.services import notify
from recipes.models import MAX_PHOTOS, ChefProfile, Status


class ThriftQuerySet(models.QuerySet):
    def live(self):
        return self.filter(status=Status.APPROVED)

    def within_budget(self, amount):
        return self.filter(price__lte=amount)


class ThriftItem(models.Model):
    class Category(models.TextChoices):
        CLOTHES = "clothes", "General clothes"
        JERSEYS = "jerseys", "Jerseys"
        JEWELLERY = "jewellery", "Jewellery"
        SHOES = "shoes", "Shoes"
        BAGS = "bags", "Bags"
        OTHERS = "others", "Others"

    class Gender(models.TextChoices):
        MEN = "men", "Men"
        WOMEN = "women", "Women"
        UNISEX = "unisex", "Unisex"

    
    seller = models.ForeignKey(
        ChefProfile, on_delete=models.CASCADE, related_name="thrift_items"
    )
    name = models.CharField(max_length=120)
    category = models.CharField(max_length=12, choices=Category.choices, db_index=True)
    gender = models.CharField(max_length=8, choices=Gender.choices, blank=True)
    size = models.CharField(max_length=10, blank=True, help_text="Optional, e.g. 42, M or L.")
    description = models.CharField(max_length=500, blank=True)
    price = models.PositiveIntegerField(db_index=True, help_text="Asking price in KSH.")
    link = models.URLField(
        "Link to the item (optional)",blank=True,validators=[URLValidator(schemes=["http", "https"])],
        help_text="Your Instagram post, website or shop page for this item.",
    )
    status = models.CharField(
        max_length=10, choices=Status.choices, default=Status.PENDING, db_index=True
    )
    moderator_note = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)

    objects = ThriftQuerySet.as_manager()

    feed= models.ForeignKey("plan.FeedSubmission", null=True, blank=True, editable=False,
                             on_delete=models.SET_NULL, related_name="+")
    feed_ref = models.CharField(max_length=40, blank=True, editable=False)
    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.name

    @property
    def image(self):
        photos = list(self.photos.all())
        return photos[0].image if photos else None

    @property
    def place(self):
        return f"by {self.seller.name}"

    @property
    def link_label(self):
        host = urlparse(self.link).netloc.lower()
        if host.startswith("www."):
            host = host[4:]
        names = {
            "instagram.com": "Instagram",
            "tiktok.com": "TikTok",
            "x.com": "Twitter / X",
            "twitter.com": "Twitter / X",
            "facebook.com": "Facebook",
        }
        for domain, label in names.items():
            if host == domain or host.endswith("." + domain):
                return label
        return "their website"

    def approve(self):
        self.status = Status.APPROVED
        self.moderator_note = ""
        self.save()
        notify(self.seller.user, f"Your thrift \u201c{self.name}\u201d is live.")

    def reject(self, note=""):
        self.status = Status.REJECTED
        self.moderator_note = note
        self.save()
        text = f"Your thrift \u201c{self.name}\u201d needs a change."
        if note:
            text += f" {note}"
        notify(self.seller.user, text)

    def remove_for_report(self):
        user = self.seller.user
        name = self.name
        reasons = ", ".join(sorted({r.get_reason_display() for r in self.reports.all()}))
        self.delete()
        text = f"Your thrift post \u201c{name}\u201d was removed due to reports"
        text += f" ({reasons})." if reasons else "."
        notify(user, text)

    batch = models.ForeignKey("BulkBatch", null=True, blank=True, editable=False,
                              on_delete=models.SET_NULL, related_name="items")

    @property
    def unverified(self):
        return self.batch is not None and not self.batch.verified


class ThriftPhoto(models.Model):
    item = models.ForeignKey(ThriftItem, on_delete=models.CASCADE, related_name="photos")
    image = models.ImageField(upload_to="thrift")
    position = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["position", "id"]

    def clean(self):
        if self.item_id:
            others = ThriftPhoto.objects.filter(item_id=self.item_id)
            if self.pk:
                others = others.exclude(pk=self.pk)
            if others.count() >= MAX_PHOTOS:
                raise ValidationError(f"An item can have at most {MAX_PHOTOS} photos.")

    def save(self, *args, **kwargs):
        self.clean()
        super().save(*args, **kwargs)


class ThriftReport(models.Model):
    class Reason(models.TextChoices):
        SPAM = "spam", "Spam or an unrelated ad"
        OFFENSIVE = "offensive", "Offensive or inappropriate"
        SCAM = "scam", "Scam or fake item"
        COPIED = "copied", "Stolen photos or copied listing"
        OTHER = "other", "Something else"

    item = models.ForeignKey(ThriftItem, on_delete=models.CASCADE, related_name="reports")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="thrift_reports"
    )
    reason = models.CharField(max_length=12, choices=Reason.choices)
    details = models.CharField(max_length=255, blank=True)
    resolved = models.BooleanField(default=False)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        unique_together = [("item", "user")]
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.user} reported {self.item} ({self.reason})"



FREE_THRIFT_LIMIT = 20


class ThriftAllowance(models.Model):
    seller = models.OneToOneField(
        ChefProfile, on_delete=models.CASCADE, related_name="thrift_allowance"
    )
    extra_slots = models.PositiveIntegerField(default=0)

    def __str__(self):
        return f"{self.seller.name}: {self.extra_slots} extra"


def has_free_slot(seller):
    allowance = ThriftAllowance.objects.filter(seller=seller).first()
    extra = allowance.extra_slots if allowance else 0
    return seller.thrift_items.live().filter(feed__isnull=True).count() < FREE_THRIFT_LIMIT + extra

class BulkBatch(models.Model):
    seller = models.ForeignKey(ChefProfile, on_delete=models.CASCADE)
    paid_posts = models.PositiveIntegerField()
    amount = models.PositiveIntegerField()
    code = models.CharField(max_length=10, unique=True)
    phone = models.CharField(max_length=15)
    verified = models.BooleanField(default=False, editable=False)
    rejected = models.BooleanField(default=False, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.seller.name}: KSH {self.amount} ({self.code})"