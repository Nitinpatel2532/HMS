from django.db import IntegrityError, transaction
from django.http import HttpResponse
from django.utils import timezone
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from accounts.models import User
from accounts.permissions import IsAdminOrReceptionist

from .models import Invoice
from .pdf import build_invoice_pdf
from .serializers import InvoiceSerializer, PaySerializer


class InvoiceViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.CreateModelMixin,
    mixins.UpdateModelMixin,
    viewsets.GenericViewSet,
):
    """Bills. Reception and admin create, edit (while unpaid), take payment and cancel.
    Patients see their own bills. Doctors do not handle billing.

    Filters: ?status=PAID  ?patient=<id>  ?appointment=<id>  ?date_from=  ?date_to=
    """

    serializer_class = InvoiceSerializer
    http_method_names = ["get", "post", "put", "patch", "options"]

    def get_permissions(self):
        if self.action in ("list", "retrieve", "pdf"):
            return [IsAuthenticated()]
        return [IsAdminOrReceptionist()]

    def get_queryset(self):
        user = self.request.user
        queryset = Invoice.objects.select_related(
            "patient", "appointment__doctor__user", "appointment__department"
        ).prefetch_related("items")
        if user.role == User.Role.PATIENT:
            queryset = queryset.filter(patient=user)
        elif user.role == User.Role.DOCTOR:
            return queryset.none()

        params = self.request.query_params
        if params.get("status"):
            queryset = queryset.filter(status=params["status"])
        if params.get("patient") and user.role != User.Role.PATIENT:
            queryset = queryset.filter(patient_id=params["patient"])
        if params.get("appointment"):
            queryset = queryset.filter(appointment_id=params["appointment"])
        if params.get("date_from"):
            queryset = queryset.filter(created_at__date__gte=params["date_from"])
        if params.get("date_to"):
            queryset = queryset.filter(created_at__date__lte=params["date_to"])
        return queryset

    def create(self, request, *args, **kwargs):
        try:
            with transaction.atomic():
                return super().create(request, *args, **kwargs)
        except IntegrityError:
            return Response(
                {"detail": "This visit already has a bill. Open it from the visit instead."},
                status=status.HTTP_409_CONFLICT,
            )

    def _fresh(self, invoice):
        return self.get_queryset().get(pk=invoice.pk)

    @action(detail=True, methods=["post"])
    def pay(self, request, pk=None):
        invoice = self.get_object()
        if invoice.status != Invoice.Status.UNPAID:
            return Response(
                {"detail": f"This bill is already {invoice.get_status_display().lower()}."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        serializer = PaySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        invoice.status = Invoice.Status.PAID
        invoice.payment_method = serializer.validated_data["payment_method"]
        invoice.paid_at = timezone.now()
        invoice.save(update_fields=["status", "payment_method", "paid_at", "updated_at"])
        return Response(InvoiceSerializer(self._fresh(invoice)).data)

    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        invoice = self.get_object()
        if invoice.status != Invoice.Status.UNPAID:
            return Response(
                {"detail": "Only unpaid bills can be cancelled."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        invoice.status = Invoice.Status.CANCELLED
        invoice.save(update_fields=["status", "updated_at"])
        return Response(InvoiceSerializer(self._fresh(invoice)).data)

    @action(detail=True, methods=["get"])
    def pdf(self, request, pk=None):
        invoice = self.get_object()
        response = HttpResponse(build_invoice_pdf(invoice), content_type="application/pdf")
        response["Content-Disposition"] = f'attachment; filename="{invoice.number}.pdf"'
        return response
