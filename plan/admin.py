from django.contrib import admin
from .models import Guide, PaymentRequest, IntegrationBooking, ModeBatch, FeedSubmission
from .massposting import SECTIONS
from django.utils import timezone
from django.urls import reverse
from notifications.services import notify
from django.utils.html import format_html
from .models import Bill
from .models import Click
from .models import HomeMode


admin.site.register(HomeMode)
admin.site.register(Bill)

@admin.register(Guide)
class GuideAdmin(admin.ModelAdmin):
    list_display = ('title', 'published', 'created')
    prepopulated_fields = {'slug': ('title',)}

@admin.register(PaymentRequest)
class PaymentRequestAdmin(admin.ModelAdmin):
    list_display = ["user", "plan", "phone", "code", "approved", "created_at"]
    list_filter = ["approved", "plan"]

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        if obj.approved and "approved" in form.changed_data:
            notify(obj.user, "Featured is now active. Open + Post, then Featured.",
                   url=reverse("post_one"))


@admin.register(IntegrationBooking)
class IntegrationBookingAdmin(admin.ModelAdmin):
    list_display = ("business", "user", "plan", "contact_via", "contact", "approved", "contacted")
    list_filter = ("approved", "plan")

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        if obj.approved and "approved" in form.changed_data:
            page = "featured" if obj.plan == "featured" else "feed"
            notify(obj.user, "Your booking is approved. Tap here to continue.",
                   url=reverse(page))
            
@admin.register(FeedSubmission)
class FeedSubmissionAdmin(admin.ModelAdmin):
    list_display = ("user", "section", "link", "code", "approved", "preview")

    @admin.display(description="Products")
    def preview(self, obj):
        return format_html('<a href="{}">Preview</a>',
                           reverse("feed_preview", args=[obj.pk]))
    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        if obj.approved and "approved" in form.changed_data:
            notify(obj.user, "Your feed is approved. Tap to choose products.",
                   url=reverse("integration"))

@admin.display(description="Products")
def preview(self, obj):
    return format_html('<a href="{}">Preview</a>', reverse("feed_preview", args=[obj.pk]))

@admin.register(ModeBatch)
class ModeBatchAdmin(admin.ModelAdmin):
    list_display = ("user", "section", "amount", "code", "verified", "rejected", "created_at", "verified_at")
    readonly_fields = ("created_at", "verified_at")

    def save_model(self, request, obj, form, change):
        if obj.verified:
            obj.rejected = False
            obj.verified_at = obj.verified_at or timezone.now()
        else:
            obj.verified_at = None
        super().save_model(request, obj, form, change)
    def _set(self, queryset, ok):
        for batch in queryset:
            for _, model, _cols in SECTIONS.values():
                model.all_objects.filter(batch=batch).update(hidden=not ok)
            batch.verified, batch.rejected = ok, not ok
            batch.save()
 
    @admin.action(description="Payment confirmed")
    def confirm(self, request, queryset):
        self._set(queryset, True)
 
    @admin.action(description="Payment not confirmed: hide posts")
    def reject(self, request, queryset):
        self._set(queryset.filter(verified=False), False)

@admin.register(Click)
class ClickAdmin(admin.ModelAdmin):
    list_display = ("feed", "product", "day", "billable", "times")
    list_filter = ("feed", "billable", "day")

    @admin.display(description="Total clicks on product")
    def times(self, obj):
        return Click.objects.filter(feed=obj.feed, product=obj.product).count()