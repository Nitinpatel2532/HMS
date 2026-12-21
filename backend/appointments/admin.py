from django.contrib import admin

from .models import Appointment


@admin.register(Appointment)
class AppointmentAdmin(admin.ModelAdmin):
    list_display = ["patient", "department", "date", "blood_group", "created_at"]
    list_filter = ["department", "date"]
    search_fields = ["patient__email", "patient__first_name", "patient__last_name"]
