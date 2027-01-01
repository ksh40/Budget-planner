from django.db import models
import re
from plan.owned import BusinessOwned
class Item(BusinessOwned): 
    CATEGORY_CHOICES = [
        ('restaurants', 'Restaurants'),
        ('snack', 'Snack'),
        ('drink', 'Drink'),
    ]

    name = models.CharField(max_length=150)
    price = models.DecimalField(max_digits=8, decimal_places=2)
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES)
    place = models.CharField(max_length=150)
    area = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    instagram = models.URLField(blank=True)
    twitter = models.URLField(blank=True)
    tiktok = models.URLField(blank=True)
    website = models.URLField(blank=True)
    image = models.ImageField(upload_to='food_items/', blank=True, null=True)
    last_verified = models.DateField(auto_now=True)

    def __str__(self):
        return f"{self.name} — KSH {self.price}"


class Bundle(BusinessOwned):
    title = models.CharField(max_length=150)
    price = models.DecimalField(max_digits=8, decimal_places=2)
    description = models.TextField(blank=True)
    items = models.ManyToManyField(Item, blank=True, related_name='bundles')
    image = models.ImageField(upload_to='food_bundles/', blank=True, null=True)
    last_verified = models.DateField(auto_now=True)

    def __str__(self):
        return f"{self.title} — KSH {self.price}"

class PrivateChef(BusinessOwned):
    name = models.CharField(max_length=80)
    price_text = models.CharField(
        max_length=60,
        help_text='Shown as typed, e.g. "2,000 - 5,000" or "Depends on the event"',
    )
    price_min = models.PositiveIntegerField(
        null=True, blank=True, db_index=True,
        help_text="Lowest price as a number. Only used by the budget bar. Leave empty if it depends.",
    )
    description = models.TextField(blank=True)
    instagram = models.URLField(blank=True)
    tiktok = models.URLField(blank=True)
    twitter = models.URLField(blank=True)
    website = models.URLField(blank=True)
    phone = models.CharField(max_length=20, blank=True)
    location = models.CharField(max_length=120, blank=True, help_text="Where they work")
    image = models.ImageField(upload_to='private_chefs/', blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name

    @property
    def price_display(self):
        text = self.price_text.strip()
        return f"KSH {text}" if text[:1].isdigit() else text

    @property
    def phone_link(self):
        return re.sub(r"[^\d+]", "", self.phone)