"""Phase 3: paging, search and sign-in rate limits."""

from datetime import time

from django.core.cache import cache
from django.test import override_settings
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.settings import api_settings
from rest_framework.test import APITestCase

from accounts.models import User
from appointments.models import Appointment
from billing.models import Invoice, InvoiceItem
from doctors.testing import auth, make_doctor, make_user
from myhospital.throttling import EmailRateThrottle, IPRateThrottle


class PagingAndSearchTests(APITestCase):
    def setUp(self):
        self.reception = make_user("r@example.com", User.Role.RECEPTIONIST)
        for i in range(25):
            make_user(f"patient{i}@example.com", first_name=f"Name{i}", last_name="Kumar", phone=f"90000000{i:02d}")
        make_user("asha@example.com", first_name="Asha", last_name="Rao", phone="9876543210")
        auth(self.client, self.reception)

    def test_list_without_page_is_unchanged(self):
        response = self.client.get(reverse("patient-list"))
        self.assertIsInstance(response.data, list)
        self.assertEqual(len(response.data), 26)

    def test_page_param_returns_pages(self):
        response = self.client.get(reverse("patient-list"), {"page": 1})
        self.assertEqual(response.data["count"], 26)
        self.assertEqual(len(response.data["results"]), 20)
        self.assertIsNotNone(response.data["next"])
        second = self.client.get(reverse("patient-list"), {"page": 2})
        self.assertEqual(len(second.data["results"]), 6)
        self.assertEqual(self.client.get(reverse("patient-list"), {"page": 9}).status_code, status.HTTP_404_NOT_FOUND)

    def test_patient_search_by_name_phone_email_and_full_name(self):
        url = reverse("patient-list")
        self.assertEqual([p["email"] for p in self.client.get(url, {"search": "asha"}).data], ["asha@example.com"])
        self.assertEqual(len(self.client.get(url, {"search": "98765"}).data), 1)
        self.assertEqual(len(self.client.get(url, {"search": "Asha Rao"}).data), 1)
        self.assertEqual(len(self.client.get(url, {"search": "kumar"}).data), 25)
        self.assertEqual(len(self.client.get(url, {"search": "nobody"}).data), 0)

    def test_appointment_search_is_ignored_for_patients(self):
        doctor = make_doctor()
        asha = User.objects.get(email="asha@example.com")
        other = User.objects.get(email="patient1@example.com")
        for i, patient in enumerate((asha, other)):
            Appointment.objects.create(
                patient=patient, doctor=doctor, department=doctor.department,
                date=timezone.localdate(), start_time=time(9 + i), end_time=time(9 + i, 15),
            )
        url = reverse("appointment-list")
        self.assertEqual(len(self.client.get(url, {"search": "asha"}).data), 1)
        auth(self.client, other)
        # A patient's own list is not narrowed or widened by search.
        self.assertEqual(len(self.client.get(url, {"search": "asha"}).data), 1)
        self.assertEqual(self.client.get(url, {"search": "asha"}).data[0]["patient"], other.pk)


class BillingSearchTests(APITestCase):
    def setUp(self):
        self.reception = make_user("r@example.com", User.Role.RECEPTIONIST)
        self.asha = make_user("asha@example.com", first_name="Asha", last_name="Rao", phone="9876543210")
        self.ravi = make_user("ravi@example.com", first_name="Ravi")

        def bill(patient, amount, status_value, discount=0):
            invoice = Invoice.objects.create(patient=patient, status=status_value, discount=discount)
            InvoiceItem.objects.create(invoice=invoice, description="Fee", quantity=2, unit_price=amount)
            return invoice

        self.paid = bill(self.asha, 500, Invoice.Status.PAID, discount=100)  # 900
        bill(self.ravi, 300, Invoice.Status.PAID)  # 600
        self.unpaid = bill(self.asha, 250, Invoice.Status.UNPAID)  # 500
        bill(self.ravi, 1000, Invoice.Status.CANCELLED)
        auth(self.client, self.reception)

    def test_search_by_number_name_and_phone(self):
        url = reverse("invoice-list")
        self.assertEqual([i["id"] for i in self.client.get(url, {"search": self.paid.number}).data], [self.paid.pk])
        self.assertEqual(
            [i["id"] for i in self.client.get(url, {"search": self.unpaid.number.lower()}).data], [self.unpaid.pk]
        )
        self.assertEqual(len(self.client.get(url, {"search": "asha"}).data), 2)
        self.assertEqual(len(self.client.get(url, {"search": "98765"}).data), 2)

    def test_summary_totals(self):
        data = self.client.get(reverse("invoice-summary")).data
        self.assertEqual(data["collected"], "1500.00")
        self.assertEqual(data["paid_count"], 2)
        self.assertEqual(data["outstanding"], "500.00")
        self.assertEqual(data["unpaid_count"], 1)
        self.assertEqual(data["count"], 4)

        asha = self.client.get(reverse("invoice-summary"), {"search": "asha", "status": "PAID"}).data
        self.assertEqual(asha["collected"], "900.00")
        self.assertEqual(asha["count"], 2)

    def test_patients_cannot_see_summary(self):
        auth(self.client, self.asha)
        self.assertEqual(self.client.get(reverse("invoice-summary")).status_code, status.HTTP_403_FORBIDDEN)


RATES = {
    **api_settings.DEFAULT_THROTTLE_RATES,
    "login": "100/min",
    "login_email": "3/hour",
    "password": "2/min",
    "password_email": "100/hour",
}


class RateLimitTests(APITestCase):
    def setUp(self):
        cache.clear()
        make_user("p@example.com")
        # Throttle classes read the rates once at import; swap them for this test.
        for cls in (EmailRateThrottle, IPRateThrottle):
            original = cls.THROTTLE_RATES
            cls.THROTTLE_RATES = RATES
            self.addCleanup(setattr, cls, "THROTTLE_RATES", original)

    def login(self, email="p@example.com", ip="10.0.0.1"):
        return self.client.post(
            reverse("login"), {"email": email, "password": "wrong"}, format="json", REMOTE_ADDR=ip
        )

    def test_login_is_limited_per_email_even_across_ips(self):
        for i in range(3):
            self.assertEqual(self.login(ip=f"10.0.0.{i}").status_code, status.HTTP_401_UNAUTHORIZED)
        response = self.login(ip="10.0.0.99")
        self.assertEqual(response.status_code, status.HTTP_429_TOO_MANY_REQUESTS)
        self.assertIn("Too many attempts", response.data["detail"])
        self.assertIn("Retry-After", response)
        # Email case and spaces do not give a fresh allowance.
        self.assertEqual(self.login(email="  P@Example.com ").status_code, status.HTTP_429_TOO_MANY_REQUESTS)
        # Another account is unaffected.
        self.assertEqual(self.login(email="other@example.com").status_code, status.HTTP_401_UNAUTHORIZED)

    def test_password_reset_is_limited_per_ip(self):
        url = reverse("password-forgot")
        for i in range(2):
            response = self.client.post(url, {"email": f"u{i}@example.com"}, format="json", REMOTE_ADDR="10.1.1.1")
            self.assertEqual(response.status_code, status.HTTP_200_OK)
        response = self.client.post(url, {"email": "u9@example.com"}, format="json", REMOTE_ADDR="10.1.1.1")
        self.assertEqual(response.status_code, status.HTTP_429_TOO_MANY_REQUESTS)
        response = self.client.post(url, {"email": "u9@example.com"}, format="json", REMOTE_ADDR="10.2.2.2")
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_other_endpoints_are_not_limited(self):
        reception = make_user("r@example.com", User.Role.RECEPTIONIST)
        auth(self.client, reception)
        for _ in range(10):
            self.assertEqual(self.client.get(reverse("patient-list")).status_code, status.HTTP_200_OK)


# Tests run without collectstatic, so use storage that needs no manifest.
@override_settings(
    STORAGES={
        "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
        "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
    }
)
class ApiDocsTests(APITestCase):
    def test_docs_pages_are_public(self):
        for name in ("api-docs", "api-redoc"):
            response = self.client.get(reverse(name))
            self.assertEqual(response.status_code, status.HTTP_200_OK, name)

    def test_schema_lists_the_api_but_not_internal_endpoints(self):
        response = self.client.get(reverse("schema"), HTTP_ACCEPT="application/vnd.oai.openapi+json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        paths = response.json()["paths"]
        self.assertIn("/api/auth/login/", paths)
        self.assertIn("/api/appointments/{id}/status/", paths)
        self.assertNotIn("/api/internal/send-reminders/", paths)
        schemes = response.json()["components"]["securitySchemes"]
        self.assertEqual(schemes["jwtAuth"]["scheme"], "bearer")
