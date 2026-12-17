from django.db import models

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