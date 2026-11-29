from django.db import models


class DecemberQuerySet(models.QuerySet):
    def on_show(self, today):
        """Hide posts whose dates have passed (a single start date counts as one day)."""
        return self.exclude(end_date__lt=today).exclude(
            end_date__isnull=True, start_date__lt=today
        )


class DecemberPost(models.Model):
    """Added by the admin only. Events from the Events mode are NOT stored here:
    the December page reads them live, so edits and new events flow through."""

    class Category(models.TextChoices):
        RECREATIONAL = "recreational", "Recreational"
        EVENTS = "events", "Events"
        FOOD = "food", "Food"

    # Must fill in
    name = models.CharField("Name of product or service", max_length=150)
    location = models.CharField(max_length=150)
    price = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    description = models.TextField()
    category = models.CharField(max_length=14, choices=Category.choices, db_index=True)

    # Optional
    start_date = models.DateField(blank=True, null=True)
    end_date = models.DateField(blank=True, null=True, help_text="Leave empty for a single day.")
    discount_tag = models.CharField(max_length=30, blank=True, help_text="e.g. 20% OFF")
    instagram = models.URLField(blank=True)
    tiktok = models.URLField(blank=True)
    twitter = models.URLField(blank=True)
    website = models.URLField(blank=True)
    image = models.ImageField(upload_to="december/", blank=True, null=True)

    objects = DecemberQuerySet.as_manager()

    class Meta:
        ordering = ["price", "name"]

    def __str__(self):
        return f"{self.name} — KSH {self.price}"
