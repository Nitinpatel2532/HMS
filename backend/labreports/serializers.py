from django.utils import timezone
from rest_framework import serializers

from accounts.models import User
from appointments.models import Appointment

from .models import LabReport

MAX_BYTES = 5 * 1024 * 1024
ALLOWED_TYPES = {
    "application/pdf": b"%PDF",
    "image/jpeg": b"\xff\xd8\xff",
    "image/png": b"\x89PNG",
}


class LabReportSerializer(serializers.ModelSerializer):
    uploaded_by_name = serializers.SerializerMethodField()
    can_download = serializers.SerializerMethodField()
    can_delete = serializers.SerializerMethodField()

    class Meta:
        model = LabReport
        fields = [
            "id",
            "patient",
            "appointment",
            "title",
            "report_date",
            "notes",
            "file_name",
            "content_type",
            "size",
            "uploaded_by_name",
            "can_download",
            "can_delete",
            "created_at",
        ]
        read_only_fields = fields

    def get_uploaded_by_name(self, obj) -> str:
        u = obj.uploaded_by
        if u is None:
            return ""
        prefix = "Dr. " if u.role == User.Role.DOCTOR else ""
        return f"{prefix}{u.full_name or u.email}"

    def get_can_download(self, obj) -> bool:
        from .access import can_download

        return can_download(self.context["request"].user, obj)

    def get_can_delete(self, obj) -> bool:
        from .access import can_delete

        return can_delete(self.context["request"].user, obj)


class UploadSerializer(serializers.Serializer):
    patient = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.filter(role=User.Role.PATIENT), required=False
    )
    appointment = serializers.PrimaryKeyRelatedField(
        queryset=Appointment.objects.all(), required=False, allow_null=True
    )
    title = serializers.CharField(max_length=120)
    report_date = serializers.DateField()
    notes = serializers.CharField(max_length=255, required=False, allow_blank=True, default="")
    file = serializers.FileField()

    def validate_report_date(self, value):
        if value > timezone.localdate():
            raise serializers.ValidationError("Report date cannot be in the future.")
        return value

    def validate_file(self, upload):
        if upload.size > MAX_BYTES:
            raise serializers.ValidationError("The file is larger than 5 MB.")
        content_type = (upload.content_type or "").split(";")[0].strip().lower()
        signature = ALLOWED_TYPES.get(content_type)
        head = upload.read(8)
        upload.seek(0)
        # Check the file's first bytes too, not just the type the browser claims.
        if signature is None or not head.startswith(signature):
            raise serializers.ValidationError("Upload a PDF, JPG or PNG file.")
        upload.checked_type = content_type
        return upload

    def validate(self, attrs):
        user = self.context["request"].user
        if user.role == User.Role.PATIENT:
            attrs["patient"] = user
        elif not attrs.get("patient"):
            raise serializers.ValidationError({"patient": "Choose the patient."})
        appointment = attrs.get("appointment")
        if appointment and appointment.patient_id != attrs["patient"].pk:
            raise serializers.ValidationError({"appointment": "This visit belongs to another patient."})
        return attrs

    def create(self, validated_data):
        upload = validated_data.pop("file")
        return LabReport.objects.create(
            uploaded_by=self.context["request"].user,
            file_name=upload.name[:150],
            content_type=upload.checked_type,
            size=upload.size,
            data=upload.read(),
            **validated_data,
        )
