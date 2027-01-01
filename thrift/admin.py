from django.contrib import admin
from django.db.models import Count
from recipes.models import Status
from .models import ThriftItem, ThriftPhoto, ThriftReport, ThriftAllowance, BulkBatch


admin.site.register(ThriftAllowance)

@admin.action(description="Approve selected")
def approve(modeladmin, request, queryset):
    for obj in queryset:
        obj.approve()


@admin.action(description="Hide selected (type the reason in Moderator note first)")
def reject(modeladmin, request, queryset):
    for obj in queryset:
        obj.reject(obj.moderator_note)


@admin.action(description="Remove selected posts because of reports (tells the seller)")
def remove_for_report(modeladmin, request, queryset):
    for obj in queryset:
        obj.remove_for_report()


class ThriftPhotoInline(admin.TabularInline):
    model = ThriftPhoto
    extra = 1
    max_num = 4


@admin.register(ThriftItem)
class ThriftItemAdmin(admin.ModelAdmin):
    list_display = ("name", "seller", "category", "price", "status", "report_count", "created_at")
    list_filter = ("status", "category", "gender")
    search_fields = ("name", "seller__user__username", "seller__display_name")
    inlines = [ThriftPhotoInline]
    actions = [remove_for_report, reject, approve]

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(_reports=Count("reports"))

    @admin.display(description="Reports", ordering="_reports")
    def report_count(self, obj):
        return obj._reports


@admin.action(description="Mark selected reports as resolved")
def mark_resolved(modeladmin, request, queryset):
    queryset.update(resolved=True)


@admin.action(description="Remove the reported posts (tells the sellers)")
def remove_reported_items(modeladmin, request, queryset):
    items = {r.item for r in queryset.select_related("item__seller__user")}
    for item in items:
        item.remove_for_report()


@admin.register(ThriftReport)
class ThriftReportAdmin(admin.ModelAdmin):
    list_display = ("item", "user", "reason", "resolved", "created_at")
    list_filter = ("resolved", "reason")
    search_fields = ("item__name", "user__username", "details")
    actions = [mark_resolved, remove_reported_items]

@admin.register(BulkBatch)
class BulkBatchAdmin(admin.ModelAdmin):
    list_display = ["username", "phone", "paid_posts", "amount", "code",
                    "verified", "rejected", "created_at"]
    actions = ["verify", "reject"]

    @admin.display(description="Username")
    def username(self, batch):
        return batch.seller.user.username

    @admin.action(description="Payment confirmed")
    def verify(self, request, queryset):
        for batch in queryset.filter(verified=False):
            allowance, _ = ThriftAllowance.objects.get_or_create(seller=batch.seller)
            allowance.extra_slots += batch.paid_posts
            allowance.save()
            batch.items.update(status=Status.APPROVED, moderator_note="")
            batch.verified = True
            batch.rejected = False
            batch.save()

    @admin.action(description="Payment not confirmed: hide its posts")
    def reject(self, request, queryset):
        for batch in queryset.filter(verified=False):
            batch.items.update(status=Status.REJECTED,
                               moderator_note="Payment not confirmed.")
            batch.rejected = True
            batch.save()
