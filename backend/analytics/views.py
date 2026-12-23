from datetime import timedelta
from decimal import Decimal

from django.db.models import Count, DecimalField, ExpressionWrapper, F, Q, Sum
from django.db.models.functions import TruncDate
from django.utils import timezone
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema, inline_serializer
from rest_framework import serializers
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import User
from accounts.permissions import IsAdmin
from appointments.models import Appointment
from billing.models import Invoice, InvoiceItem
from doctors.models import DoctorProfile

RANGES = {7, 30, 90, 365}
S = Appointment.Status
LINE_AMOUNT = ExpressionWrapper(
    F("quantity") * F("unit_price"), output_field=DecimalField(max_digits=14, decimal_places=2)
)


def money(value):
    return str((value or Decimal("0")).quantize(Decimal("0.01")))


def revenue_by_day(start, end):
    """Paid amount per payment day: line items minus each bill's discount."""
    paid = {"invoice__status": Invoice.Status.PAID, "invoice__paid_at__date__range": (start, end)}
    items = (
        InvoiceItem.objects.filter(**paid)
        .annotate(day=TruncDate("invoice__paid_at"))
        .values("day")
        .annotate(amount=Sum(LINE_AMOUNT))
    )
    discounts = (
        Invoice.objects.filter(status=Invoice.Status.PAID, paid_at__date__range=(start, end))
        .annotate(day=TruncDate("paid_at"))
        .values("day")
        .annotate(amount=Sum("discount"))
    )
    totals = {row["day"]: row["amount"] or Decimal("0") for row in items}
    for row in discounts:
        totals[row["day"]] = totals.get(row["day"], Decimal("0")) - (row["amount"] or Decimal("0"))
    return totals


class SummaryView(APIView):
    """GET /api/analytics/?days=30 — numbers for the admin dashboard."""

    permission_classes = [IsAdmin]

    @extend_schema(
        parameters=[OpenApiParameter("days", OpenApiTypes.INT, enum=sorted(RANGES), default=30)],
        responses=OpenApiTypes.OBJECT,
    )
    def get(self, request):
        try:
            days = int(request.query_params.get("days", 30))
        except ValueError:
            days = 30
        days = days if days in RANGES else 30
        end = timezone.localdate()
        start = end - timedelta(days=days - 1)

        visits = Appointment.objects.filter(date__range=(start, end))
        by_status = dict(visits.values_list("status").annotate(n=Count("id")))
        booked_total = sum(by_status.values())

        revenue = revenue_by_day(start, end)
        appointments_by_day = dict(
            visits.exclude(status=S.CANCELLED).values_list("date").annotate(n=Count("id"))
        )
        completed_by_day = dict(
            visits.filter(status=S.COMPLETED).values_list("date").annotate(n=Count("id"))
        )
        series = []
        for i in range(days):
            day = start + timedelta(days=i)
            series.append(
                {
                    "date": day,
                    "appointments": appointments_by_day.get(day, 0),
                    "completed": completed_by_day.get(day, 0),
                    "revenue": money(revenue.get(day)),
                }
            )

        departments = (
            visits.exclude(status=S.CANCELLED)
            .values("department__name")
            .annotate(appointments=Count("id"), completed=Count("id", filter=Q(status=S.COMPLETED)))
            .order_by("-appointments", "department__name")
        )
        doctors = (
            DoctorProfile.objects.annotate(
                visit_count=Count(
                    "appointments",
                    filter=Q(appointments__date__range=(start, end))
                    & ~Q(appointments__status=S.CANCELLED),
                ),
                completed_count=Count(
                    "appointments",
                    filter=Q(appointments__date__range=(start, end), appointments__status=S.COMPLETED),
                ),
            )
            .filter(visit_count__gt=0)
            .select_related("user", "department")
            .order_by("-completed_count", "-visit_count")[:5]
        )

        unpaid = InvoiceItem.objects.filter(invoice__status=Invoice.Status.UNPAID).aggregate(
            s=Sum(LINE_AMOUNT)
        )["s"] or Decimal("0")
        unpaid -= Invoice.objects.filter(status=Invoice.Status.UNPAID).aggregate(s=Sum("discount"))[
            "s"
        ] or Decimal("0")

        methods = {}
        for method, _label in Invoice.PaymentMethod.choices:
            items = InvoiceItem.objects.filter(
                invoice__status=Invoice.Status.PAID,
                invoice__payment_method=method,
                invoice__paid_at__date__range=(start, end),
            ).aggregate(s=Sum(LINE_AMOUNT))["s"] or Decimal("0")
            disc = Invoice.objects.filter(
                status=Invoice.Status.PAID, payment_method=method, paid_at__date__range=(start, end)
            ).aggregate(s=Sum("discount"))["s"] or Decimal("0")
            methods[method] = money(items - disc)

        patients = User.objects.filter(role=User.Role.PATIENT)
        return Response(
            {
                "days": days,
                "start": start,
                "end": end,
                "totals": {
                    "patients": patients.count(),
                    "new_patients": patients.filter(date_joined__date__range=(start, end)).count(),
                    "active_doctors": DoctorProfile.objects.filter(is_active=True, user__is_active=True).count(),
                    "appointments": booked_total - by_status.get(S.CANCELLED, 0),
                    "completed": by_status.get(S.COMPLETED, 0),
                    "cancelled": by_status.get(S.CANCELLED, 0),
                    "revenue": money(sum(revenue.values(), Decimal("0"))),
                    "unpaid": money(unpaid),
                },
                "by_status": {s: by_status.get(s, 0) for s, _ in S.choices},
                "series": series,
                "departments": [
                    {
                        "name": d["department__name"],
                        "appointments": d["appointments"],
                        "completed": d["completed"],
                    }
                    for d in departments
                ],
                "top_doctors": [
                    {
                        "id": d.pk,
                        "name": d.user.full_name,
                        "department": d.department.name,
                        "appointments": d.visit_count,
                        "completed": d.completed_count,
                    }
                    for d in doctors
                ],
                "payment_methods": methods,
            }
        )


class PublicStatsView(APIView):
    """A few live numbers for the public home page. No personal data."""

    permission_classes = [AllowAny]
    authentication_classes = []

    @extend_schema(
        responses=inline_serializer(
            "PublicStats",
            {
                "doctors": serializers.IntegerField(),
                "departments": serializers.IntegerField(),
                "visits_completed": serializers.IntegerField(),
                "patients": serializers.IntegerField(),
            },
        )
    )
    def get(self, request):
        doctors = DoctorProfile.objects.filter(is_active=True, user__is_active=True, department__is_active=True)
        return Response(
            {
                "doctors": doctors.count(),
                "departments": doctors.values("department").distinct().count(),
                "visits_completed": Appointment.objects.filter(status=S.COMPLETED).count(),
                "patients": User.objects.filter(role=User.Role.PATIENT, is_active=True).count(),
            }
        )
