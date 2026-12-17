from django.contrib import admin
from .models import Guide
@admin.register(Guide)
class GuideAdmin(admin.ModelAdmin):
    list_display = ('title', 'published', 'created')
    prepopulated_fields = {'slug': ('title',)}