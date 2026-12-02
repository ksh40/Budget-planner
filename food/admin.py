from django.contrib import admin
from import_export.admin import ImportExportModelAdmin
from .models import Item, Bundle, PrivateChef


@admin.register(Item)
class ItemAdmin(ImportExportModelAdmin):
    list_display = ('name', 'price', 'category', 'place')
admin.site.register(Bundle)

@admin.register(PrivateChef)
class PrivateChefAdmin(ImportExportModelAdmin):
    list_display = ('name', 'price_text', 'location')