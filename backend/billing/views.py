import re

from django.db import IntegrityError, transaction
from django.db.models import DecimalField, ExpressionWrapper, F, Q, Sum, Value
from django.db.models.functions import Coalesce
from django.http import HttpResponse
from django.utils import timezone
from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import serializers
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from accounts.models import User
from accounts.permissions import IsAdminOrReceptionist
from audit.log import Action, record
from demo.scope import demo_scoped
from myhospital.schema import PDF_RESPONSE, DetailResponse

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
             ?search=<bill no., patient name or mobile>
    Add ?page= for pages. /invoices/summary/ gives totals for the same filters.
    """

    serializer_class = InvoiceSerializer
    http_method_names = ["get", "post", "put", "patch", "options"]

    def get_permissions(self):
        if self.action == "summary":
            return [IsAdminOrReceptionist()]
        if self.action in ("list", "retrieve", "pdf"):
            return [IsAuthenticated()]
        return [IsAdminOrReceptionist()]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):  # building /api/docs/
            return Invoice.objects.none()
        user = self.request.user
        queryset = Invoice.objects.select_related(
            "patient", "appointment__doctor__user", "appointment__department"
        ).prefetch_related("items")
        if user.role == User.Role.PATIENT:
            queryset = queryset.filter(patient=user)
        elif user.role == User.Role.DOCTOR:
            return queryset.none()
        queryset = demo_scoped(queryset, user)

        params = self.request.query_params
        if params.get("status") and self.action != "summary":
            queryset = queryset.filter(status=params["status"])
        if params.get("patient") and user.role != User.Role.PATIENT:
            queryset = queryset.filter(patient_id=params["patient"])
        if params.get("appointment"):
            queryset = queryset.filter(appointment_id=params["appointment"])
        if params.get("date_from"):
            queryset = queryset.filter(created_at__date__gte=params["date_from"])
        if params.get("date_to"):
            queryset = queryset.filter(created_at__date__lte=params["date_to"])
        term = params.get("search", "").strip()
        if term:
            match = Q(patient__first_name__icontains=term) | Q(patient__last_name__icontains=term) | Q(
                patient__phone__icontains=term
            )
            # "INV-2026-00012" or just "12" finds bill 12.
            number = re.fullmatch(r"(?:INV-\d{4}-)?0*(\d+)", term, flags=re.IGNORECASE)
            if number:
                match |= Q(pk=int(number.group(1)))
            queryset = queryset.filter(match)
        return queryset

    def perform_create(self, serializer):
        invoice = serializer.save()
        record(
            self.request,
            Action.INVOICE_CREATED,
            f"Created bill {invoice.number} for {invoice.patient.full_name or invoice.patient.email} (Rs. {invoice.total})",
            target=invoice,
        )

    def perform_update(self, serializer):
        invoice = serializer.save()
        record(self.request, Action.INVOICE_UPDATED, f"Edited bill {invoice.number} (Rs. {invoice.total})", target=invoice)

    @extend_schema(
        responses=inline_serializer(
            "InvoiceSummary",
            {
                "collected": serializers.DecimalField(max_digits=12, decimal_places=2),
                "paid_count": serializers.IntegerField(),
                "outstanding": serializers.DecimalField(max_digits=12, decimal_places=2),
                "unpaid_count": serializers.IntegerField(),
                "count": serializers.IntegerField(),
            },
        )
    )
    @action(detail=False, methods=["get"])
    def summary(self, request):
        """Totals for the current filters (ignores ?status and paging)."""
        queryset = self.filter_queryset(self.get_queryset())
        line_total = ExpressionWrapper(F("items__quantity") * F("items__unit_price"), output_field=DecimalField())
        money = DecimalField(max_digits=12, decimal_places=2)

        def total_for(status_value):
            rows = queryset.filter(status=status_value).order_by()
            gross = rows.aggregate(v=Coalesce(Sum(line_total), Value(0), output_field=money))["v"]
            discount = rows.aggregate(v=Coalesce(Sum("discount"), Value(0), output_field=money))["v"]
            return gross - discount, rows.count()

        collected, paid_count = total_for(Invoice.Status.PAID)
        outstanding, unpaid_count = total_for(Invoice.Status.UNPAID)
        return Response(
            {
                "collected": f"{collected:.2f}",
                "paid_count": paid_count,
                "outstanding": f"{outstanding:.2f}",
                "unpaid_count": unpaid_count,
                "count": queryset.count(),
            }
        )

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

    @extend_schema(request=PaySerializer, responses={200: InvoiceSerializer, 400: DetailResponse})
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
        record(
            request,
            Action.INVOICE_PAID,
            f"Took payment for {invoice.number}: Rs. {invoice.total} by {invoice.get_payment_method_display()}",
            target=invoice,
        )
        return Response(InvoiceSerializer(self._fresh(invoice)).data)

    @extend_schema(request=None, responses={200: InvoiceSerializer, 400: DetailResponse})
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
        record(request, Action.INVOICE_CANCELLED, f"Cancelled bill {invoice.number}", target=invoice)
        return Response(InvoiceSerializer(self._fresh(invoice)).data)

    @extend_schema(responses=PDF_RESPONSE)
    @action(detail=True, methods=["get"])
    def pdf(self, request, pk=None):
        invoice = self.get_object()
        response = HttpResponse(build_invoice_pdf(invoice), content_type="application/pdf")
        response["Content-Disposition"] = f'attachment; filename="{invoice.number}.pdf"'
        return response
