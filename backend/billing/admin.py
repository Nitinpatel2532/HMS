from django.contrib import admin

from .models import Invoice, InvoiceItem


class InvoiceItemInline(admin.TabularInline):
    model = InvoiceItem
    extra = 0


@admin.register(Invoice)
class InvoiceAdmin(admin.ModelAdmin):
    list_display = ["__str__", "patient", "status", "payment_method", "created_at", "paid_at"]
    list_filter = ["status", "payment_method"]
    search_fields = ["patient__email", "patient__first_name", "patient__last_name", "patient__phone"]
    raw_id_fields = ["patient", "appointment", "created_by"]
    inlines = [InvoiceItemInline]
