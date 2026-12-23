import re

from django.contrib.auth.password_validation import validate_password
from django.utils import timezone
from rest_framework import serializers

from .models import User

PHONE_RE = re.compile(r"^\+?\d{10,14}$")


def validate_phone_number(value):
    value = value.replace(" ", "").replace("-", "")
    if value and not PHONE_RE.match(value):
        raise serializers.ValidationError("Enter a valid phone number (10 to 14 digits).")
    return value


class UserSerializer(serializers.ModelSerializer):
    full_name = serializers.CharField(read_only=True)
    age = serializers.IntegerField(read_only=True)

    class Meta:
        model = User
        fields = [
            "id",
            "email",
            "first_name",
            "last_name",
            "full_name",
            "phone",
            "blood_group",
            "address",
            "gender",
            "date_of_birth",
            "age",
            "role",
            "is_email_verified",
            "is_demo",
            "date_joined",
        ]
        read_only_fields = ["id", "email", "role", "is_email_verified", "is_demo", "date_joined"]

    def validate_phone(self, value):
        return validate_phone_number(value)

    def validate_date_of_birth(self, value):
        if value and value > timezone.localdate():
            raise serializers.ValidationError("Date of birth cannot be in the future.")
        return value


class PatientCreateSerializer(UserSerializer):
    """Reception or admin registers a walk-in patient. No password is set: the patient
    can set one later with "Forgot password" if they want to use the portal."""

    class Meta(UserSerializer.Meta):
        read_only_fields = ["id", "role", "is_email_verified", "is_demo", "date_joined"]
        extra_kwargs = {
            "email": {"validators": []},
            "first_name": {"required": True, "allow_blank": False},
            "last_name": {"required": True, "allow_blank": False},
            "phone": {"required": True, "allow_blank": False},
        }

    def validate_email(self, value):
        value = value.strip().lower()
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError("An account with this email already exists.")
        return value

    def create(self, validated_data):
        return User.objects.create_user(role=User.Role.PATIENT, password=None, **validated_data)


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, style={"input_type": "password"})

    class Meta:
        model = User
        fields = ["first_name", "last_name", "email", "phone", "password"]
        extra_kwargs = {
            # Uniqueness is checked case-insensitively in validate_email.
            "email": {"validators": []},
            "first_name": {"required": True, "allow_blank": False},
            "last_name": {"required": True, "allow_blank": False},
            "phone": {"required": True, "allow_blank": False},
        }

    def validate_email(self, value):
        value = value.strip().lower()
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError("An account with this email already exists.")
        return value

    def validate_phone(self, value):
        return validate_phone_number(value)

    def validate(self, attrs):
        user = User(**{k: v for k, v in attrs.items() if k != "password"})
        validate_password(attrs["password"], user)
        return attrs

    def create(self, validated_data):
        return User.objects.create_user(role=User.Role.PATIENT, **validated_data)


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(style={"input_type": "password"})


class VerifyOTPSerializer(serializers.Serializer):
    email = serializers.EmailField()
    otp = serializers.RegexField(r"^\d{6}$", error_messages={"invalid": "OTP must be 6 digits."})


class ForgotPasswordSerializer(serializers.Serializer):
    email = serializers.EmailField()


class ResetPasswordSerializer(serializers.Serializer):
    email = serializers.EmailField()
    otp = serializers.RegexField(r"^\d{6}$", error_messages={"invalid": "OTP must be 6 digits."})
    new_password = serializers.CharField(style={"input_type": "password"})


class LogoutSerializer(serializers.Serializer):
    refresh = serializers.CharField()


class OTPChallengeResponse(serializers.Serializer):
    otp_required = serializers.BooleanField()
    email = serializers.EmailField()
    detail = serializers.CharField()


class TokenResponse(serializers.Serializer):
    refresh = serializers.CharField()
    access = serializers.CharField(help_text="Send as: Authorization: Bearer <access>")
    user = UserSerializer()
