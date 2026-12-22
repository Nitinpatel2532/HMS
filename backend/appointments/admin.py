from django.contrib import admin

from .models import Appointment


@admin.register(Appointment)
class AppointmentAdmin(admin.ModelAdmin):
    list_display = ["patient", "doctor", "department", "date", "start_time", "status"]
    list_filter = ["status", "department", "date"]
    search_fields = ["patient__email", "patient__first_name", "doctor__user__first_name"]
