from django.contrib import admin
from import_export import resources
from import_export.admin import ImportExportModelAdmin
from .models import Punguza, Joint


class PunguzaResource(resources.ModelResource):
    class Meta:
        model = Punguza
        import_id_fields = ('name', 'place')
        fields = ('name', 'price', 'place', 'area','description',
            'instagram', 'twitter', 'tiktok', 'website', 'image')
        skip_unchanged = True
        report_skipped = True


@admin.register(Punguza)
class PunguzaAdmin(ImportExportModelAdmin):
    resource_classes = [PunguzaResource]
    list_display = ('name', 'price', 'place')


@admin.register(Joint)
class JointAdmin(admin.ModelAdmin):
    list_display = ('name', 'location', 'price', 'tag', 'happy_hours')
    list_filter = ('tag',)
    search_fields = ('name', 'location')

    @admin.display(description='Happy hours')
    def happy_hours(self, obj):
        if obj.tag == obj.Tag.HAPPY_HOUR:
            return f'{obj.happy_from} to {obj.happy_to}'
        return ''