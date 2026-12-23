from datetime import date as date_cls

from django.db import transaction
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema, inline_serializer
from rest_framework import serializers
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from accounts.models import User
from accounts.permissions import HasRole, IsAdmin
from audit.log import Action, record

from .models import Availability, DoctorProfile
from .serializers import DoctorSerializer, DoctorWriteSerializer, ScheduleSerializer
from .slots import available_slots, booking_window

IsDoctor = HasRole.for_roles(User.Role.DOCTOR)


class DoctorViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.CreateModelMixin,
    mixins.UpdateModelMixin,
    viewsets.GenericViewSet,
):
    """Doctors. Public read (active only); admins create and edit.

    Doctors are deactivated, never deleted, so their appointment history stays intact.
    """

    http_method_names = ["get", "post", "patch", "put", "options"]

    def get_permissions(self):
        if self.action in ("list", "retrieve", "slots"):
            return [AllowAny()]
        if self.action == "me":
            return [IsDoctor()]
        if self.action == "schedule":
            return [IsAuthenticated()]
        return [IsAdmin()]

    def get_serializer_class(self):
        if self.action in ("create", "partial_update", "update"):
            return DoctorWriteSerializer
        return DoctorSerializer

    PUBLIC_ACTIONS = ("list", "retrieve", "slots")

    def get_queryset(self):
        queryset = DoctorProfile.objects.select_related("user", "department").prefetch_related(
            "availability"
        )
        user = self.request.user
        is_admin = user.is_authenticated and user.role == User.Role.ADMIN
        show_inactive = is_admin and self.request.query_params.get("include_inactive") == "1"
        if self.action in self.PUBLIC_ACTIONS and not show_inactive:
            queryset = queryset.filter(
                is_active=True, user__is_active=True, department__is_active=True
            )
        department = self.request.query_params.get("department")
        if department:
            queryset = queryset.filter(department_id=department)
        return queryset

    def perform_create(self, serializer):
        doctor = serializer.save()
        record(self.request, Action.DOCTOR_SAVED, f"Added doctor Dr. {doctor.user.full_name}", target=doctor)

    def perform_update(self, serializer):
        doctor = serializer.save()
        state = "" if doctor.is_active else " (inactive)"
        record(self.request, Action.DOCTOR_SAVED, f"Updated Dr. {doctor.user.full_name}{state}", target=doctor)

    @extend_schema(responses=DoctorSerializer)
    @action(detail=False, methods=["get"])
    def me(self, request):
        profile = DoctorProfile.objects.filter(user=request.user).first()
        if profile is None:
            return Response(
                {"detail": "No doctor profile yet. Ask the admin to set it up."},
                status=status.HTTP_404_NOT_FOUND,
            )
        return Response(DoctorSerializer(profile, context={"request": request}).data)

    @extend_schema(methods=["GET"], responses=DoctorSerializer)
    @extend_schema(methods=["PUT"], request=ScheduleSerializer, responses=DoctorSerializer)
    @action(detail=True, methods=["get", "put"])
    def schedule(self, request, pk=None):
        """Weekly working hours. Admins can edit any doctor's; doctors their own."""
        doctor = self.get_object()
        if request.method == "GET":
            return Response(DoctorSerializer(doctor, context={"request": request}).data)

        is_owner = doctor.user_id == request.user.pk
        if not (request.user.role == User.Role.ADMIN or is_owner):
            raise PermissionDenied("You can only edit your own schedule.")

        serializer = ScheduleSerializer(data=request.data, context={"doctor": doctor})
        serializer.is_valid(raise_exception=True)
        with transaction.atomic():
            if "slot_minutes" in serializer.validated_data:
                doctor.slot_minutes = serializer.validated_data["slot_minutes"]
                doctor.save(update_fields=["slot_minutes"])
            doctor.availability.all().delete()
            Availability.objects.bulk_create(
                Availability(doctor=doctor, **block)
                for block in serializer.validated_data["availability"]
            )
        doctor.refresh_from_db()
        record(request, Action.SCHEDULE_SAVED, f"Changed working hours of Dr. {doctor.user.full_name}", target=doctor)
        return Response(DoctorSerializer(doctor, context={"request": request}).data)

    @extend_schema(
        parameters=[OpenApiParameter("date", OpenApiTypes.DATE, required=True)],
        responses=inline_serializer(
            "DoctorSlots",
            {
                "date": serializers.DateField(),
                "slot_minutes": serializers.IntegerField(),
                "bookable_from": serializers.DateField(),
                "bookable_until": serializers.DateField(),
                "slots": serializers.ListField(child=serializers.CharField(), help_text="HH:MM start times"),
            },
        ),
    )
    @action(detail=True, methods=["get"])
    def slots(self, request, pk=None):
        """Free slots for one date: /api/doctors/<id>/slots/?date=2026-12-25"""
        doctor = self.get_object()
        raw = request.query_params.get("date", "")
        try:
            day = date_cls.fromisoformat(raw)
        except ValueError:
            return Response(
                {"detail": "Pass a date as YYYY-MM-DD."}, status=status.HTTP_400_BAD_REQUEST
            )
        first_day, last_day = booking_window()
        return Response(
            {
                "date": day.isoformat(),
                "slot_minutes": doctor.slot_minutes,
                "bookable_from": first_day.isoformat(),
                "bookable_until": last_day.isoformat(),
                "slots": [s.strftime("%H:%M") for s in available_slots(doctor, day)],
            }
        )
