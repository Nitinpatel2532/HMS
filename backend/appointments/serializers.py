from rest_framework import serializers

from doctors.models import DoctorProfile
from doctors.slots import available_slots, booking_window, slot_end

from .models import Appointment
from .rules import allowed_statuses


class AppointmentSerializer(serializers.ModelSerializer):
    patient_name = serializers.CharField(source="patient.full_name", read_only=True)
    patient_email = serializers.EmailField(source="patient.email", read_only=True)
    patient_phone = serializers.CharField(source="patient.phone", read_only=True)
    doctor_name = serializers.CharField(source="doctor.user.full_name", read_only=True)
    department_name = serializers.CharField(source="department.name", read_only=True)
    start_time = serializers.TimeField(format="%H:%M", read_only=True)
    end_time = serializers.TimeField(format="%H:%M", read_only=True)
    allowed_statuses = serializers.SerializerMethodField()

    class Meta:
        model = Appointment
        fields = [
            "id",
            "patient",
            "patient_name",
            "patient_email",
            "patient_phone",
            "doctor",
            "doctor_name",
            "department",
            "department_name",
            "date",
            "start_time",
            "end_time",
            "status",
            "reason",
            "allowed_statuses",
            "created_at",
        ]
        read_only_fields = fields

    def get_allowed_statuses(self, obj):
        request = self.context.get("request")
        if not request or not request.user.is_authenticated:
            return []
        return allowed_statuses(obj, request.user)


class BookAppointmentSerializer(serializers.Serializer):
    doctor = serializers.PrimaryKeyRelatedField(
        queryset=DoctorProfile.objects.select_related("user", "department")
    )
    date = serializers.DateField()
    start_time = serializers.TimeField(input_formats=["%H:%M", "%H:%M:%S"])
    reason = serializers.CharField(max_length=255, required=False, allow_blank=True, default="")

    def validate(self, attrs):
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
        return Appointment.objects.create(
            patient=self.context["request"].user,
            doctor=doctor,
            department=doctor.department,
            date=validated_data["date"],
            start_time=validated_data["start_time"],
            end_time=slot_end(doctor, validated_data["date"], validated_data["start_time"]),
            reason=validated_data["reason"],
        )


class StatusSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=Appointment.Status.choices)
