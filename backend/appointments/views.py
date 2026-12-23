from django.db import IntegrityError, transaction
from django.db.models import Q
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from accounts.models import User
from accounts.permissions import HasRole
from audit.log import Action, record
from demo.scope import demo_scoped

from .models import Appointment
from .notifications import notify, notify_status
from .rules import allowed_statuses
from .serializers import AppointmentSerializer, BookAppointmentSerializer, StatusSerializer


class AppointmentViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.CreateModelMixin,
    viewsets.GenericViewSet,
):
    """Patients book and see their own appointments, doctors see theirs, admin and
    reception see all.

    Filters: ?status=BOOKED  ?date=2026-12-25  ?scope=today|upcoming|past
             ?doctor=<id>  ?department=<id>  ?patient=<id> (staff)
             ?search=<patient name, email or mobile> (staff)
    Add ?page= to get the list in pages.
    """

    serializer_class = AppointmentSerializer

    def get_permissions(self):
        if self.action == "create":
            return [HasRole.for_roles(User.Role.PATIENT, User.Role.RECEPTIONIST, User.Role.ADMIN)()]
        return [IsAuthenticated()]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):  # building /api/docs/
            return Appointment.objects.none()
        user = self.request.user
        queryset = Appointment.objects.select_related(
            "patient", "doctor__user", "department", "consultation"
        ).prefetch_related("invoices")
        if user.role == User.Role.PATIENT:
            queryset = queryset.filter(patient=user)
        elif user.role == User.Role.DOCTOR:
            queryset = queryset.filter(doctor__user=user)
        queryset = demo_scoped(queryset, user)

        params = self.request.query_params
        if params.get("status"):
            queryset = queryset.filter(status=params["status"])
        if params.get("date"):
            queryset = queryset.filter(date=params["date"])
        if params.get("doctor"):
            queryset = queryset.filter(doctor_id=params["doctor"])
        if params.get("department"):
            queryset = queryset.filter(department_id=params["department"])
        if params.get("patient") and user.role != User.Role.PATIENT:
            queryset = queryset.filter(patient_id=params["patient"])
        term = params.get("search", "").strip()
        if term and user.role != User.Role.PATIENT:
            queryset = queryset.filter(
                Q(patient__first_name__icontains=term)
                | Q(patient__last_name__icontains=term)
                | Q(patient__email__icontains=term)
                | Q(patient__phone__icontains=term)
            )

        today = timezone.localdate()
        scope = params.get("scope")
        if scope == "today":
            queryset = queryset.filter(date=today)
        elif scope == "upcoming":
            queryset = queryset.filter(date__gte=today)
        elif scope == "past":
            queryset = queryset.filter(date__lt=today).order_by("-date", "-start_time")
        return queryset

    def create(self, request, *args, **kwargs):
        serializer = BookAppointmentSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        try:
            with transaction.atomic():
                appointment = serializer.save()
                notify(appointment, "booked")
        except IntegrityError:
            # Someone else took the slot between our check and the insert,
            # or the patient already has a visit at this time.
            return Response(
                {"detail": "This slot was just taken or clashes with another visit. Please pick another time."},
                status=status.HTTP_409_CONFLICT,
            )
        record(
            request,
            Action.APPOINTMENT_BOOKED,
            f"Booked {appointment.patient.full_name or appointment.patient.email} with "
            f"Dr. {appointment.doctor.user.full_name} on {appointment.date:%d %b %Y} {appointment.start_time:%H:%M}",
            target=appointment,
        )
        data = AppointmentSerializer(appointment, context={"request": request}).data
        return Response(data, status=status.HTTP_201_CREATED)

    @extend_schema(request=StatusSerializer, responses=AppointmentSerializer)
    @action(detail=True, methods=["post"], url_path="status")
    def set_status(self, request, pk=None):
        appointment = self.get_object()
        serializer = StatusSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        new_status = serializer.validated_data["status"]

        if new_status not in allowed_statuses(appointment, request.user):
            return Response(
                {"detail": f"You cannot mark this appointment as {new_status.lower()}."},
                status=status.HTTP_403_FORBIDDEN,
            )

        old_status = appointment.status
        with transaction.atomic():
            appointment.status = new_status
            appointment.save(update_fields=["status", "updated_at"])
            notify_status(appointment)
        record(
            request,
            Action.APPOINTMENT_STATUS,
            f"{appointment.get_status_display()} appointment #{appointment.pk} "
            f"({appointment.patient.full_name or appointment.patient.email}, {appointment.date:%d %b}); "
            f"was {old_status.lower()}",
            target=appointment,
        )
        return Response(AppointmentSerializer(appointment, context={"request": request}).data)
