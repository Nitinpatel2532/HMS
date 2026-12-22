from django.contrib import admin

from .models import Availability, DoctorProfile


class AvailabilityInline(admin.TabularInline):
    model = Availability
    extra = 0


@admin.register(DoctorProfile)
class DoctorProfileAdmin(admin.ModelAdmin):
    list_display = ["__str__", "department", "experience_years", "consultation_fee", "is_active"]
    list_filter = ["department", "is_active"]
    search_fields = ["user__email", "user__first_name", "user__last_name"]
    inlines = [AvailabilityInline]
