from drf_spectacular.utils import extend_schema_field, inline_serializer
from rest_framework import serializers

from accounts.models import User
from demo.scope import patient_allowed
from doctors.models import DoctorProfile
from doctors.slots import available_slots, booking_window, slot_end

from .models import Appointment
from .rules import allowed_statuses


class AppointmentSerializer(serializers.ModelSerializer):
    patient_name = serializers.CharField(source="patient.full_name", read_only=True)
    patient_email = serializers.EmailField(source="patient.email", read_only=True)
    patient_phone = serializers.CharField(source="patient.phone", read_only=True)
    patient_age = serializers.IntegerField(source="patient.age", read_only=True)
    patient_gender = serializers.CharField(source="patient.get_gender_display", read_only=True)
    patient_blood_group = serializers.CharField(source="patient.blood_group", read_only=True)
    doctor_name = serializers.CharField(source="doctor.user.full_name", read_only=True)
    department_name = serializers.CharField(source="department.name", read_only=True)
    consultation_fee = serializers.DecimalField(
        source="doctor.consultation_fee", max_digits=8, decimal_places=2, read_only=True
    )
    start_time = serializers.TimeField(format="%H:%M", read_only=True)
    end_time = serializers.TimeField(format="%H:%M", read_only=True)
    allowed_statuses = serializers.SerializerMethodField()
    has_consultation = serializers.SerializerMethodField()
    invoice = serializers.SerializerMethodField()

    class Meta:
        model = Appointment
        fields = [
            "id",
            "patient",
            "patient_name",
            "patient_email",
            "patient_phone",
            "patient_age",
            "patient_gender",
            "patient_blood_group",
            "doctor",
            "doctor_name",
            "department",
            "department_name",
            "consultation_fee",
            "date",
            "start_time",
            "end_time",
            "status",
            "reason",
            "allowed_statuses",
            "has_consultation",
            "invoice",
            "created_at",
        ]
        read_only_fields = fields

    def get_allowed_statuses(self, obj) -> list[str]:
        request = self.context.get("request")
        if not request or not request.user.is_authenticated:
            return []
        return allowed_statuses(obj, request.user)

    def get_has_consultation(self, obj) -> bool:
        return hasattr(obj, "consultation")

    @extend_schema_field(
        inline_serializer(
            "AppointmentInvoiceRef",
            {"id": serializers.IntegerField(), "status": serializers.CharField()},
            allow_null=True,
        )
    )
    def get_invoice(self, obj):
        """The visit's current bill (not cancelled), or None."""
        live = [i for i in obj.invoices.all() if i.status != "CANCELLED"]
        return {"id": live[0].pk, "status": live[0].status} if live else None


class BookAppointmentSerializer(serializers.Serializer):
    """Patients book for themselves. Reception and admin book for a patient (`patient`);
    those bookings start confirmed, because the patient is at the desk or on the phone."""

    patient = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.filter(role=User.Role.PATIENT, is_active=True), required=False
    )
    doctor = serializers.PrimaryKeyRelatedField(
        queryset=DoctorProfile.objects.select_related("user", "department")
    )
    date = serializers.DateField()
    start_time = serializers.TimeField(input_formats=["%H:%M", "%H:%M:%S"])
    reason = serializers.CharField(max_length=255, required=False, allow_blank=True, default="")

    def validate(self, attrs):
        user = self.context["request"].user
        if user.role == User.Role.PATIENT:
            attrs["patient"] = user
        elif not attrs.get("patient"):
            raise serializers.ValidationError({"patient": "Choose the patient for this appointment."})
        elif not patient_allowed(user, attrs["patient"]):
            raise serializers.ValidationError({"patient": "Demo accounts can book demo patients only."})

        doctor = attrs["doctor"]
        if not (doctor.is_active and doctor.user.is_active and doctor.department.is_active):
            raise serializers.ValidationError({"doctor": "This doctor is not taking appointments."})

        first_day, last_day = booking_window()
        if attrs["date"] < first_day:
            raise serializers.ValidationError({"date": "Appointment date cannot be in the past."})
        if attrs["date"] > last_day:
            raise serializers.ValidationError(
                {"date": f"You can book up to {last_day:%d %b %Y} only."}
            )

        if attrs["start_time"] not in available_slots(doctor, attrs["date"]):
            raise serializers.ValidationError(
                {"start_time": "This slot is not available. Please pick another one."}
            )
        return attrs

    def create(self, validated_data):
        doctor = validated_data["doctor"]
        booked_by_staff = self.context["request"].user.role != User.Role.PATIENT
        return Appointment.objects.create(
            patient=validated_data["patient"],
            status=Appointment.Status.CONFIRMED if booked_by_staff else Appointment.Status.BOOKED,
            doctor=doctor,
            department=doctor.department,
            date=validated_data["date"],
            start_time=validated_data["start_time"],
            end_time=slot_end(doctor, validated_data["date"], validated_data["start_time"]),
            reason=validated_data["reason"],
        )


class StatusSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=Appointment.Status.choices)
