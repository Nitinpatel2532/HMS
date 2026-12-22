from django.contrib.auth.password_validation import validate_password
from django.db import transaction
from rest_framework import serializers

from accounts.models import User
from accounts.serializers import validate_phone_number
from departments.models import Department

from .models import Availability, DoctorProfile


class AvailabilitySerializer(serializers.ModelSerializer):
    weekday_name = serializers.CharField(source="get_weekday_display", read_only=True)
    start_time = serializers.TimeField(format="%H:%M")
    end_time = serializers.TimeField(format="%H:%M")

    class Meta:
        model = Availability
        fields = ["weekday", "weekday_name", "start_time", "end_time"]

    def validate(self, attrs):
        if attrs["end_time"] <= attrs["start_time"]:
            raise serializers.ValidationError("End time must be after start time.")
        return attrs


def validate_schedule(blocks, slot_minutes):
    """Blocks on the same day must not overlap and must fit at least one slot."""
    from datetime import datetime, timedelta

    by_day = {}
    for block in blocks:
        start = datetime.combine(datetime.today(), block["start_time"])
        end = datetime.combine(datetime.today(), block["end_time"])
        if end - start < timedelta(minutes=slot_minutes):
            raise serializers.ValidationError(
                f"Each block must be at least {slot_minutes} minutes (one slot) long."
            )
        by_day.setdefault(block["weekday"], []).append((block["start_time"], block["end_time"]))

    for weekday, ranges in by_day.items():
        ranges.sort()
        for (_, prev_end), (next_start, _) in zip(ranges, ranges[1:]):
            if next_start < prev_end:
                day = Availability.Weekday(weekday).label
                raise serializers.ValidationError(f"Time blocks on {day} overlap.")


class DepartmentBriefSerializer(serializers.ModelSerializer):
    class Meta:
        model = Department
        fields = ["id", "name"]


class DoctorSerializer(serializers.ModelSerializer):
    """Doctor as shown to everyone. Contact details are only included for staff."""

    name = serializers.CharField(source="user.full_name", read_only=True)
    first_name = serializers.CharField(source="user.first_name", read_only=True)
    last_name = serializers.CharField(source="user.last_name", read_only=True)
    department = DepartmentBriefSerializer(read_only=True)
    availability = AvailabilitySerializer(many=True, read_only=True)

    class Meta:
        model = DoctorProfile
        fields = [
            "id",
            "name",
            "first_name",
            "last_name",
            "department",
            "qualification",
            "experience_years",
            "consultation_fee",
            "bio",
            "slot_minutes",
            "is_active",
            "availability",
        ]

    def to_representation(self, instance):
        data = super().to_representation(instance)
        request = self.context.get("request")
        user = getattr(request, "user", None)
        if user and user.is_authenticated and user.role != User.Role.PATIENT:
            data["email"] = instance.user.email
            data["phone"] = instance.user.phone
        return data


class DoctorWriteSerializer(serializers.ModelSerializer):
    """Admin creates or edits a doctor: the user account and the profile together."""

    first_name = serializers.CharField(max_length=150)
    last_name = serializers.CharField(max_length=150, allow_blank=True, required=False, default="")
    email = serializers.EmailField()
    phone = serializers.CharField(max_length=15, allow_blank=True, required=False, default="")
    password = serializers.CharField(
        write_only=True, required=False, allow_blank=True, style={"input_type": "password"}
    )
    department = serializers.PrimaryKeyRelatedField(queryset=Department.objects.all())

    class Meta:
        model = DoctorProfile
        fields = [
            "first_name",
            "last_name",
            "email",
            "phone",
            "password",
            "department",
            "qualification",
            "experience_years",
            "consultation_fee",
            "bio",
            "slot_minutes",
            "is_active",
        ]

    def validate_email(self, value):
        value = value.strip().lower()
        duplicate = User.objects.filter(email__iexact=value)
        if self.instance:
            duplicate = duplicate.exclude(pk=self.instance.user_id)
        if duplicate.exists():
            raise serializers.ValidationError("An account with this email already exists.")
        return value

    def validate_phone(self, value):
        return validate_phone_number(value)

    def validate_department(self, value):
        if not value.is_active:
            raise serializers.ValidationError("This department is inactive.")
        return value

    def validate_consultation_fee(self, value):
        if value < 0:
            raise serializers.ValidationError("Fee cannot be negative.")
        return value

    def validate(self, attrs):
        password = attrs.get("password")
        if password:
            validate_password(password)
        return attrs

    USER_FIELDS = ("first_name", "last_name", "email", "phone")

    @transaction.atomic
    def create(self, validated_data):
        user_data = {f: validated_data.pop(f) for f in self.USER_FIELDS if f in validated_data}
        password = validated_data.pop("password", "") or None
        # Without a password the doctor sets one with "Forgot password".
        user = User.objects.create_user(password=password, role=User.Role.DOCTOR, **user_data)
        return DoctorProfile.objects.create(user=user, **validated_data)

    @transaction.atomic
    def update(self, instance, validated_data):
        user = instance.user
        for field in self.USER_FIELDS:
            if field in validated_data:
                setattr(user, field, validated_data.pop(field))
        password = validated_data.pop("password", "")
        if password:
            user.set_password(password)
        if "is_active" in validated_data:
            user.is_active = validated_data["is_active"]
        user.save()
        return super().update(instance, validated_data)

    def to_representation(self, instance):
        return DoctorSerializer(instance, context=self.context).data


class ScheduleSerializer(serializers.Serializer):
    slot_minutes = serializers.ChoiceField(choices=DoctorProfile.SLOT_CHOICES, required=False)
    availability = AvailabilitySerializer(many=True)

    def validate(self, attrs):
        slot_minutes = attrs.get("slot_minutes") or self.context["doctor"].slot_minutes
        validate_schedule(attrs["availability"], slot_minutes)
        return attrs
