from datetime import time, timedelta
from decimal import Decimal

from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import User
from appointments.models import Appointment
from billing.models import Invoice, InvoiceItem
from doctors.testing import auth, make_doctor, make_user

S = Appointment.Status


class AnalyticsTests(APITestCase):
    def setUp(self):
        self.admin = make_user("admin@example.com", User.Role.ADMIN)
        self.doctor = make_doctor()
        self.patient = make_user("p@example.com")
        today = timezone.localdate()
        self.today = today

        def visit(day, status_, start):
            return Appointment.objects.create(
                patient=self.patient,
                doctor=self.doctor,
                department=self.doctor.department,
                date=day,
                start_time=time(start),
                end_time=time(start, 15),
                status=status_,
            )

        done = visit(today, S.COMPLETED, 10)
        visit(today, S.CANCELLED, 11)
        visit(today - timedelta(days=3), S.CONFIRMED, 12)
        visit(today - timedelta(days=60), S.COMPLETED, 13)  # outside the 30-day range

        paid = Invoice.objects.create(
            patient=self.patient,
            appointment=done,
            status=Invoice.Status.PAID,
            payment_method="UPI",
            paid_at=timezone.now(),
            discount=Decimal("50"),
        )
        InvoiceItem.objects.create(invoice=paid, description="Consultation", unit_price=Decimal("500"))
        InvoiceItem.objects.create(invoice=paid, description="ECG", quantity=2, unit_price=Decimal("200"))
        unpaid = Invoice.objects.create(patient=self.patient)
        InvoiceItem.objects.create(invoice=unpaid, description="X-ray", unit_price=Decimal("300"))

    def test_admin_summary(self):
        auth(self.client, self.admin)
        response = self.client.get(reverse("analytics-summary"), {"days": 30})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        totals = response.data["totals"]
        self.assertEqual(totals["appointments"], 2)  # cancelled and old visits excluded
        self.assertEqual(totals["completed"], 1)
        self.assertEqual(totals["cancelled"], 1)
        self.assertEqual(totals["revenue"], "850.00")  # 500 + 2*200 - 50
        self.assertEqual(totals["unpaid"], "300.00")
        self.assertEqual(totals["patients"], 1)
        self.assertEqual(len(response.data["series"]), 30)
        self.assertEqual(response.data["series"][-1]["revenue"], "850.00")
        self.assertEqual(response.data["series"][-1]["appointments"], 1)
        self.assertEqual(response.data["departments"][0]["name"], "Cardiology")
        self.assertEqual(response.data["top_doctors"][0]["completed"], 1)
        self.assertEqual(response.data["payment_methods"]["UPI"], "850.00")
        self.assertEqual(response.data["payment_methods"]["CASH"], "0.00")

    def test_bad_range_falls_back_to_30(self):
        auth(self.client, self.admin)
        response = self.client.get(reverse("analytics-summary"), {"days": "abc"})
        self.assertEqual(response.data["days"], 30)

    def test_admin_only(self):
        for user in (self.patient, self.doctor.user, make_user("r@example.com", User.Role.RECEPTIONIST)):
            auth(self.client, user)
            self.assertEqual(self.client.get(reverse("analytics-summary")).status_code, 403)


class PublicStatsTests(APITestCase):
    def test_counts_active_doctors_and_departments_only(self):
        make_doctor("a@example.com")
        hidden = make_doctor("b@example.com")
        hidden.is_active = False
        hidden.save()
        data = self.client.get(reverse("public-stats")).data
        self.assertEqual(data["doctors"], 1)
        self.assertEqual(data["departments"], 1)
        self.assertEqual(set(data), {"doctors", "departments", "visits_completed", "patients"})
