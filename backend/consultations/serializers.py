from rest_framework import serializers

from .models import Consultation, PrescriptionItem

MAX_MEDICINES = 30


class PrescriptionItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = PrescriptionItem
        fields = ["medicine", "dosage", "duration", "instructions"]

    def validate_medicine(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("Enter the medicine name.")
        return value


class ConsultationSerializer(serializers.ModelSerializer):
    medicines = PrescriptionItemSerializer(many=True, required=False)
    complete = serializers.BooleanField(write_only=True, required=False, default=False)

    class Meta:
        model = Consultation
        fields = [
            "blood_pressure",
            "pulse",
            "temperature",
            "weight",
            "spo2",
            "symptoms",
            "diagnosis",
            "advice",
            "follow_up_date",
            "medicines",
            "complete",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["created_at", "updated_at"]

    def validate_blood_pressure(self, value):
        value = value.replace(" ", "")
        if value:
            parts = value.split("/")
            if len(parts) != 2 or not all(p.isdigit() for p in parts):
                raise serializers.ValidationError("Write blood pressure like 120/80.")
        return value

    def validate_medicines(self, value):
        if len(value) > MAX_MEDICINES:
            raise serializers.ValidationError(f"Up to {MAX_MEDICINES} medicines per visit.")
        return value

    def validate(self, attrs):
        appointment = self.context["appointment"]
        if attrs.get("follow_up_date") and attrs["follow_up_date"] <= appointment.date:
            raise serializers.ValidationError(
                {"follow_up_date": "Follow-up must be after the visit date."}
            )
        if attrs.get("complete") and not attrs.get("diagnosis", "").strip():
            raise serializers.ValidationError(
                {"diagnosis": "Write a diagnosis before completing the visit."}
            )
        return attrs

    def save_for(self, appointment):
        """Create or replace the notes for this appointment."""
        data = dict(self.validated_data)
        medicines = data.pop("medicines", [])
        data.pop("complete", None)
        consultation, _ = Consultation.objects.update_or_create(
            appointment=appointment, defaults=data
        )
        consultation.medicines.all().delete()
        PrescriptionItem.objects.bulk_create(
            PrescriptionItem(consultation=consultation, position=i, **item)
            for i, item in enumerate(medicines)
        )
        return consultation


class HistoryItemSerializer(serializers.Serializer):
    """A past visit of the same patient, for the doctor's side panel."""

    id = serializers.IntegerField()
    date = serializers.DateField()
    doctor_name = serializers.CharField(source="doctor.user.full_name")
    department_name = serializers.CharField(source="department.name")
    diagnosis = serializers.CharField(source="consultation.diagnosis")
    symptoms = serializers.CharField(source="consultation.symptoms")
    medicines = PrescriptionItemSerializer(source="consultation.medicines", many=True)
