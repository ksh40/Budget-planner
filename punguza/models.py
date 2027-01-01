from django.db import models
from django.core.exceptions import ValidationError
from plan.owned import BusinessOwned
class Punguza(BusinessOwned): 
    name = models.CharField(max_length=100)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    place = models.CharField(max_length=100, blank=True)
    description = models.TextField(blank=True)
    instagram = models.URLField(blank=True)
    twitter = models.URLField(blank=True)
    tiktok = models.URLField(blank=True)
    website = models.URLField(blank=True)
    image = models.ImageField(upload_to='drinks/', blank=True, null=True)
    last_verified = models.DateField(auto_now=True)

    def __str__(self):
        return f"{self.name} — KSH {self.price}"

class Joint(BusinessOwned):
    class Tag(models.TextChoices):
        MUST_ORDER = 'must_order', 'Must order something'
        ENTRY_FEE = 'entry_fee', 'Entry fee'
        HAPPY_HOUR = 'happy_hour', 'Happy hour'
        GENERAL = 'general', 'General'

    name = models.CharField(max_length=100)
    location = models.CharField(max_length=100)
    price = models.DecimalField(
        max_digits=10, decimal_places=2,
        help_text='Cocktail price, entry fee, or the cheapest thing you must order.',
    )
    tag = models.CharField(max_length=12, choices=Tag.choices, blank=True)
    happy_from = models.CharField(max_length=40, blank=True, help_text='e.g. Fri 5pm')
    happy_to = models.CharField(max_length=40, blank=True, help_text='e.g. Fri 8pm')
    description = models.TextField(blank=True)
    image = models.ImageField(upload_to='joints/', blank=True, null=True)
    instagram = models.URLField(blank=True)
    twitter = models.URLField(blank=True)
    tiktok = models.URLField(blank=True)
    website = models.URLField(blank=True)
    last_verified = models.DateField(auto_now=True)

    class Meta:
        verbose_name = 'joint / happy hour'
        verbose_name_plural = 'joints + happy hours'

    def clean(self):
        if self.tag == self.Tag.HAPPY_HOUR and not (self.happy_from and self.happy_to):
            raise ValidationError('A happy hour needs a "from" and a "to" (a time or a day).')

    def __str__(self):
        return f'{self.name}, {self.location}: KSH {self.price}'
