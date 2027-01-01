from django.db import models
from django.conf import settings
from .billing_models import Bill, Click, ProductLink, Seen, HomeMode

class Guide(models.Model):
    title = models.CharField(max_length=120)
    slug = models.SlugField(unique=True)
    summary = models.CharField(max_length=200, blank=True)
    body = models.TextField(help_text='Separate paragraphs with a blank line.')
    published = models.BooleanField(default=True)
    created = models.DateField(auto_now_add=True)

    class Meta:
        ordering = ['-created']

    def __str__(self):
        return self.title

class PaymentRequest(models.Model):
    class Plan(models.TextChoices):
        PARTNER = "partner", "Partner self-posting"
        FEATURED = "featured", "Featured"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    plan = models.CharField(max_length=10, choices=Plan.choices)
    phone = models.CharField(max_length=15)
    code = models.CharField("M-Pesa code", max_length=10, unique=True)
    approved = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    section = models.CharField(
        "Where should your products appear?", max_length=20, blank=True, default="thrift",
        choices=[("food", "Food & Drinks"), ("activities", "Activities"),
                 ("events", "Events"), ("punguza", "Nitapunguza"),
                 ("students", "Student offers"), ("thrift", "Thrifting & Others")])
    link = models.URLField("Website or product feed link", blank=True)
    contact_via = models.CharField(
        "Where are you most active?", max_length=10, blank=True, default="whatsapp",
        choices=[("whatsapp", "WhatsApp"), ("email", "Email"), ("instagram", "Instagram"),
                 ("tiktok", "TikTok"), ("x", "X")])
    contact = models.CharField("Your number, email or social link", max_length=100, blank=True)
    reminded = models.BooleanField(default=False, editable=False)

    def __str__(self):
        return f"{self.user} {self.plan} {self.code}"

class IntegrationBooking(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    business = models.CharField("Business name", max_length=120)
    website = models.URLField("Website or product feed link", max_length=200, blank=True)
    phone = models.CharField("Phone number", max_length=15, blank=True)
    contact_via = models.CharField(
        "Where are you most active?", max_length=10, default="whatsapp",
        choices=[
            ("whatsapp", "WhatsApp"), ("call", "Phone call"),
            ("instagram", "Instagram"), ("tiktok", "TikTok"),
            ("x", "X"), ("email", "Email"),
        ],
    )
    contact = models.CharField(
        "Number, @username or email there", max_length=100, default="")
    section = models.CharField(
        "Where should your products appear?", max_length=20, default="thrift",
        choices=[
            ("food", "Food & Drinks"), ("activities", "Activities"),
            ("events", "Events"), ("punguza", "Nitapunguza"),
            ("students", "Student offers"), ("thrift", "Thrifting & Others"),
            ("december", "December To Remember"),
        ],
    )
    notes = models.TextField("What do you sell?", max_length=500, blank=True)
    contacted = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    plan = models.CharField(max_length=10, default="partner",
        choices=[("partner", "Partner"), ("featured", "Featured")])
    approved = models.BooleanField(default=False)

    def __str__(self):
        return self.business

class ModeBatch(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    section = models.CharField(max_length=40)
    amount = models.PositiveIntegerField(default=0)
    phone = models.CharField(max_length=15, blank=True) 
    code = models.CharField(max_length=10, unique=True, null=True, blank=True)
    verified = models.BooleanField("Payment confirmed", default=False)
    rejected = models.BooleanField("Payment not received", default=False)
    verified_at = models.DateTimeField(null=True, blank=True, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
 
    def __str__(self):
        return f"{self.user} {self.section} KSH {self.amount}"



class FeedSubmission(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE
    )
    section = models.CharField(
        "Where should your products appear?",
        max_length=20,
        choices=IntegrationBooking._meta.get_field("section").choices,
        default="thrift"
    )
    link = models.URLField("Your product feed link")

    phone = models.CharField(
        "M-Pesa number you paid from",
        max_length=15,
        blank=True,
        default=""
    )

    code = models.CharField(
        "M-Pesa code",
        max_length=10,
        unique=True,
        null=True,
        blank=True
    )

    approved = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user} - {self.section}"

class BannerPick(models.Model):
    key = models.CharField(max_length=80, unique=True)