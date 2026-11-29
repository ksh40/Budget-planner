from django.contrib import admin
from import_export import resources
from import_export.admin import ImportExportModelAdmin

from .models import DecemberPost

CATEGORY_ALIASES = {
    "recreational": "recreational",
    "recreation": "recreational",
    "events": "events",
    "event": "events",
    "food": "food",
}


class DecemberPostResource(resources.ModelResource):
    """CSV columns. Re-uploading a row with the same name + location updates that post
    instead of adding a duplicate. Photos can't come from a CSV: add them in the admin."""

    class Meta:
        model = DecemberPost
        import_id_fields = ("name", "location")
        fields = (
            "name", "location", "price", "description", "category",
            "start_date", "end_date", "discount_tag",
            "instagram", "tiktok", "twitter", "website",
        )
        export_order = fields
        skip_unchanged = True
        report_skipped = True

    def before_import_row(self, row, **kwargs):
        # Accept "Food", "food", "Event" ... and turn them into the stored values.
        category = (row.get("category") or "").strip().lower()
        row["category"] = CATEGORY_ALIASES.get(category, category)


@admin.register(DecemberPost)
class DecemberPostAdmin(ImportExportModelAdmin):
    list_display = ("name", "category", "price", "location", "start_date", "end_date", "discount_tag")
    list_filter = ("category",)
    search_fields = ("name", "location")
    fields = (
        "name", "location", "price", "description", "category",
        "start_date", "end_date", "discount_tag",
        "instagram", "tiktok", "twitter", "website", "image",
    )


# Works with both older and newer django-import-export versions.
if hasattr(ImportExportModelAdmin, "resource_classes"):
    DecemberPostAdmin.resource_classes = [DecemberPostResource]
else:
    DecemberPostAdmin.resource_class = DecemberPostResource
