from django.db import transaction
from drf_spectacular.utils import extend_schema_field, inline_serializer
from rest_framework import serializers

from accounts.models import User
from appointments.models import Appointment
from demo.scope import patient_allowed

from .models import Invoice, InvoiceItem

MAX_ITEMS = 30


class InvoiceItemSerializer(serializers.ModelSerializer):
    amount = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)

    class Meta:
        model = InvoiceItem
        fields = ["description", "quantity", "unit_price", "amount"]

    def validate_description(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("Enter what this charge is for.")
        return value


class InvoiceSerializer(serializers.ModelSerializer):
    number = serializers.CharField(read_only=True)
    items = InvoiceItemSerializer(many=True)
    subtotal = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)
    total = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)
    patient = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.filter(role=User.Role.PATIENT), required=False
    )
    appointment = serializers.PrimaryKeyRelatedField(
        queryset=Appointment.objects.select_related("patient", "doctor__user", "department"),
        required=False,
        allow_null=True,
    )
    patient_name = serializers.CharField(source="patient.full_name", read_only=True)
    patient_phone = serializers.CharField(source="patient.phone", read_only=True)
    visit = serializers.SerializerMethodField()

    class Meta:
        model = Invoice
        fields = [
            "id",
            "number",
            "patient",
            "patient_name",
            "patient_phone",
            "appointment",
            "visit",
            "status",
            "items",
            "subtotal",
            "discount",
            "total",
            "notes",
            "payment_method",
            "paid_at",
            "created_at",
        ]
        read_only_fields = ["status", "payment_method", "paid_at", "created_at"]
        validators = []  # The one-bill-per-visit rule is checked in validate() with a clear message.

    @extend_schema_field(
        inline_serializer(
            "InvoiceVisit",
            {
                "date": serializers.DateField(),
                "start_time": serializers.CharField(),
                "doctor_name": serializers.CharField(),
                "department_name": serializers.CharField(),
            },
            allow_null=True,
        )
    )
    def get_visit(self, obj):
        a = obj.appointment
        if a is None:
            return None
        return {
            "date": a.date,
            "start_time": a.start_time.strftime("%H:%M"),
            "doctor_name": a.doctor.user.full_name,
            "department_name": a.department.name,
        }

    def validate_items(self, value):
        if not value:
            raise serializers.ValidationError("Add at least one charge.")
        if len(value) > MAX_ITEMS:
            raise serializers.ValidationError(f"Up to {MAX_ITEMS} charges per bill.")
        return value

    def validate(self, attrs):
        if self.instance is not None and self.instance.status != Invoice.Status.UNPAID:
            raise serializers.ValidationError("Only unpaid bills can be changed.")

        appointment = attrs.get("appointment", getattr(self.instance, "appointment", None))
        patient = attrs.get("patient", getattr(self.instance, "patient", None))
        if appointment is not None:
            if appointment.status == Appointment.Status.CANCELLED:
                raise serializers.ValidationError({"appointment": "This visit was cancelled."})
            if patient is not None and patient.pk != appointment.patient_id:
                raise serializers.ValidationError({"patient": "This visit belongs to another patient."})
            attrs["patient"] = appointment.patient
            if self.instance is None and appointment.invoices.exclude(status=Invoice.Status.CANCELLED).exists():
                raise serializers.ValidationError(
                    {"appointment": "This visit already has a bill. Open it instead of making a new one."}
                )
        elif patient is None:
            raise serializers.ValidationError({"patient": "Choose the patient for this bill."})
        request = self.context.get("request")
        if request is not None and not patient_allowed(request.user, attrs.get("patient", patient)):
            raise serializers.ValidationError({"patient": "Demo accounts can bill demo patients only."})

        items = attrs.get("items")
        if items is not None:
            subtotal = sum(i["unit_price"] * i["quantity"] for i in items)
            discount = attrs.get("discount", getattr(self.instance, "discount", 0))
            if discount > subtotal:
                raise serializers.ValidationError({"discount": "Discount cannot be more than the bill."})
        return attrs

    def _save_items(self, invoice, items):
        invoice.items.all().delete()
        InvoiceItem.objects.bulk_create(
            InvoiceItem(invoice=invoice, position=i, **item) for i, item in enumerate(items)
        )

    @transaction.atomic
    def create(self, validated_data):
        items = validated_data.pop("items")
        invoice = Invoice.objects.create(created_by=self.context["request"].user, **validated_data)
        self._save_items(invoice, items)
        return invoice

    @transaction.atomic
    def update(self, instance, validated_data):
        items = validated_data.pop("items", None)
        validated_data.pop("appointment", None)  # A bill stays on its visit.
        validated_data.pop("patient", None)
        for field, value in validated_data.items():
            setattr(instance, field, value)
        instance.save()
        if items is not None:
            self._save_items(instance, items)
        return instance


class PaySerializer(serializers.Serializer):
    payment_method = serializers.ChoiceField(choices=Invoice.PaymentMethod.choices)
