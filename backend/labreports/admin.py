from django.contrib import admin

from .models import LabReport


@admin.register(LabReport)
class LabReportAdmin(admin.ModelAdmin):
    list_display = ["title", "patient", "report_date", "file_name", "size", "uploaded_by", "created_at"]
    search_fields = ["title", "patient__email", "patient__first_name", "patient__last_name"]
    raw_id_fields = ["patient", "appointment", "uploaded_by"]
    exclude = ["data"]
    readonly_fields = ["file_name", "content_type", "size", "uploaded_by", "created_at"]
