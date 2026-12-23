from django.db import transaction
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import serializers
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import User
from appointments.models import Appointment
from appointments.serializers import AppointmentSerializer
from audit.log import Action, record
from demo.scope import demo_scoped
from myhospital.schema import PDF_RESPONSE, DetailResponse

from .access import can_edit, can_see_history, can_view
from .models import Consultation
from .pdf import build_prescription_pdf
from .serializers import ConsultationSerializer, HistoryItemSerializer


def visible_appointment(request, pk):
    """The appointment, if this user may know it exists at all (else 404)."""
    user = request.user
    queryset = Appointment.objects.select_related("patient", "doctor__user", "department")
    if user.role == User.Role.PATIENT:
        queryset = queryset.filter(patient=user)
    elif user.role == User.Role.DOCTOR:
        queryset = queryset.filter(doctor__user=user)
    queryset = demo_scoped(queryset, user)
    return get_object_or_404(queryset, pk=pk)


def get_consultation(appointment):
    return (
        Consultation.objects.prefetch_related("medicines").filter(appointment=appointment).first()
    )


class ConsultationView(APIView):
    """GET or PUT /api/appointments/<id>/consultation/

    GET returns {"consultation": {...} or null, "can_edit": bool}.
    PUT (the visit's doctor) saves the notes and medicines; with "complete": true it also
    marks the visit completed.
    """

    permission_classes = [IsAuthenticated]

    @extend_schema(
        responses={
            200: inline_serializer(
                "ConsultationState",
                {"consultation": ConsultationSerializer(allow_null=True), "can_edit": serializers.BooleanField()},
            ),
            403: DetailResponse,
        }
    )
    def get(self, request, pk):
        appointment = visible_appointment(request, pk)
        if not can_view(appointment, request.user):
            return Response(
                {"detail": "You cannot see the notes for this visit."},
                status=status.HTTP_403_FORBIDDEN,
            )
        consultation = get_consultation(appointment)
        return Response(
            {
                "consultation": ConsultationSerializer(consultation).data if consultation else None,
                "can_edit": can_edit(appointment, request.user),
            }
        )

    @extend_schema(
        request=ConsultationSerializer,
        responses={
            200: inline_serializer(
                "ConsultationSaved",
                {
                    "consultation": ConsultationSerializer(),
                    "appointment": AppointmentSerializer(),
                    "can_edit": serializers.BooleanField(),
                },
            ),
            403: DetailResponse,
        },
    )
    def put(self, request, pk):
        appointment = visible_appointment(request, pk)
        if not can_edit(appointment, request.user):
            return Response(
                {"detail": "Only the visit's doctor can write notes, on or after the visit day."},
                status=status.HTTP_403_FORBIDDEN,
            )
        serializer = ConsultationSerializer(data=request.data, context={"appointment": appointment})
        serializer.is_valid(raise_exception=True)

        with transaction.atomic():
            serializer.save_for(appointment)
            if serializer.validated_data.get("complete"):
                appointment.status = Appointment.Status.COMPLETED
                appointment.save(update_fields=["status", "updated_at"])

        completed = serializer.validated_data.get("complete")
        record(
            request,
            Action.CONSULTATION_SAVED,
            f"{'Completed visit' if completed else 'Saved notes'} #{appointment.pk} for "
            f"{appointment.patient.full_name or appointment.patient.email}",
            target=appointment,
        )
        consultation = get_consultation(appointment)
        return Response(
            {
                "consultation": ConsultationSerializer(consultation).data,
                "appointment": AppointmentSerializer(appointment, context={"request": request}).data,
                "can_edit": True,
            }
        )


class PatientHistoryView(APIView):
    """GET /api/appointments/<id>/history/ — the patient's earlier completed visits."""

    permission_classes = [IsAuthenticated]

    @extend_schema(responses=HistoryItemSerializer(many=True))
    def get(self, request, pk):
        appointment = visible_appointment(request, pk)
        if not can_see_history(appointment, request.user):
            return Response(status=status.HTTP_403_FORBIDDEN)
        visits = (
            Appointment.objects.filter(
                patient=appointment.patient,
                status=Appointment.Status.COMPLETED,
                consultation__isnull=False,
            )
            .exclude(pk=appointment.pk)
            .select_related("doctor__user", "department", "consultation")
            .prefetch_related("consultation__medicines")
            .order_by("-date", "-start_time")[:20]
        )
        return Response(HistoryItemSerializer(visits, many=True).data)


class PrescriptionPDFView(APIView):
    """GET /api/appointments/<id>/prescription/ — PDF of a completed visit's prescription."""

    permission_classes = [IsAuthenticated]

    @extend_schema(responses={**PDF_RESPONSE, 404: DetailResponse})
    def get(self, request, pk):
        appointment = visible_appointment(request, pk)
        if not can_view(appointment, request.user):
            return Response(status=status.HTTP_403_FORBIDDEN)
        consultation = get_consultation(appointment)
        if consultation is None or appointment.status != Appointment.Status.COMPLETED:
            return Response(
                {"detail": "The prescription is ready once the doctor completes the visit."},
                status=status.HTTP_404_NOT_FOUND,
            )
        response = HttpResponse(build_prescription_pdf(consultation), content_type="application/pdf")
        filename = f"prescription-{appointment.date:%Y%m%d}-{appointment.pk}.pdf"
        response["Content-Disposition"] = f'attachment; filename="{filename}"'
        return response
