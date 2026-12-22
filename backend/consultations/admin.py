from django.contrib import admin

from .models import Consultation, PrescriptionItem


class PrescriptionItemInline(admin.TabularInline):
    model = PrescriptionItem
    extra = 0


@admin.register(Consultation)
class ConsultationAdmin(admin.ModelAdmin):
    list_display = ["appointment", "diagnosis", "follow_up_date", "updated_at"]
    search_fields = [
        "appointment__patient__email",
        "appointment__patient__first_name",
        "appointment__patient__last_name",
        "diagnosis",
    ]
    raw_id_fields = ["appointment"]
    inlines = [PrescriptionItemInline]
