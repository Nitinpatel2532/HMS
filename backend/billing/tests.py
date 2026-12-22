from datetime import time, timedelta
from decimal import Decimal

from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import User
from appointments.models import Appointment
from doctors.testing import auth, make_doctor, make_user

from .models import Invoice

S = Appointment.Status


class BillingTests(APITestCase):
    def setUp(self):
        self.doctor = make_doctor()
        self.patient = make_user("p@example.com", first_name="Asha", last_name="Rao", phone="9876543210")
        self.other_patient = make_user("o@example.com")
        self.reception = make_user("r@example.com", User.Role.RECEPTIONIST)
        self.admin = make_user("admin@example.com", User.Role.ADMIN)
        self.visit = Appointment.objects.create(
            patient=self.patient,
            doctor=self.doctor,
            department=self.doctor.department,
            date=timezone.localdate(),
            start_time=time(10),
            end_time=time(10, 15),
            status=S.COMPLETED,
        )
        self.url = reverse("invoice-list")

    def create(self, user=None, **data):
        auth(self.client, user or self.reception)
        payload = {
            "appointment": self.visit.pk,
            "items": [
                {"description": "Consultation", "quantity": 1, "unit_price": "500"},
                {"description": "ECG", "quantity": 2, "unit_price": "250.50"},
            ],
            "discount": "100",
        }
        payload.update(data)
        return self.client.post(self.url, payload, format="json")

    def test_reception_creates_bill_for_visit(self):
        response = self.create()
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        self.assertEqual(response.data["patient"], self.patient.pk)  # taken from the visit
        self.assertEqual(Decimal(response.data["subtotal"]), Decimal("1001.00"))
        self.assertEqual(Decimal(response.data["total"]), Decimal("901.00"))
        self.assertEqual(response.data["status"], "UNPAID")
        self.assertTrue(response.data["number"].startswith("INV-"))
        self.assertEqual(response.data["visit"]["doctor_name"], "Raj Mehra")

    def test_bill_without_visit_needs_patient(self):
        response = self.create(appointment=None)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("patient", response.data)
        response = self.create(appointment=None, patient=self.other_patient.pk)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_visit_and_patient_must_match(self):
        response = self.create(patient=self.other_patient.pk)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_one_live_bill_per_visit(self):
        first = self.create()
        second = self.create()
        self.assertEqual(second.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("already has a bill", str(second.data["appointment"]))
        self.client.post(reverse("invoice-cancel", args=[first.data["id"]]))
        self.assertEqual(self.create().status_code, status.HTTP_201_CREATED)

    def test_validation(self):
        self.assertEqual(self.create(items=[]).status_code, status.HTTP_400_BAD_REQUEST)
        response = self.create(discount="5000")
        self.assertIn("discount", response.data)
        response = self.create(items=[{"description": " ", "quantity": 1, "unit_price": "10"}])
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        response = self.create(items=[{"description": "X", "quantity": 0, "unit_price": "10"}])
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        response = self.create(items=[{"description": "X", "quantity": 1, "unit_price": "-1"}])
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_cancelled_visit_cannot_be_billed(self):
        self.visit.status = S.CANCELLED
        self.visit.save()
        self.assertEqual(self.create().status_code, status.HTTP_400_BAD_REQUEST)

    def test_edit_while_unpaid_then_pay_locks_it(self):
        invoice_id = self.create().data["id"]
        detail = reverse("invoice-detail", args=[invoice_id])
        response = self.client.patch(
            detail, {"items": [{"description": "Consultation", "quantity": 1, "unit_price": "800"}], "discount": "0"}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        self.assertEqual(Decimal(response.data["total"]), Decimal("800.00"))

        response = self.client.post(reverse("invoice-pay", args=[invoice_id]), {"payment_method": "UPI"})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["status"], "PAID")
        self.assertEqual(response.data["payment_method"], "UPI")
        self.assertIsNotNone(response.data["paid_at"])

        self.assertEqual(self.client.patch(detail, {"discount": "10"}, format="json").status_code, 400)
        self.assertEqual(self.client.post(reverse("invoice-pay", args=[invoice_id]), {"payment_method": "CASH"}).status_code, 400)
        self.assertEqual(self.client.post(reverse("invoice-cancel", args=[invoice_id])).status_code, 400)

    def test_pay_needs_valid_method(self):
        invoice_id = self.create().data["id"]
        response = self.client.post(reverse("invoice-pay", args=[invoice_id]), {"payment_method": "GOLD"})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_permissions(self):
        invoice_id = self.create().data["id"]
        # Patients and doctors cannot create bills.
        self.assertEqual(self.create(self.patient).status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(self.create(self.doctor.user).status_code, status.HTTP_403_FORBIDDEN)

        # The patient sees their own bill, read-only.
        auth(self.client, self.patient)
        self.assertEqual([i["id"] for i in self.client.get(self.url).data], [invoice_id])
        response = self.client.post(reverse("invoice-pay", args=[invoice_id]), {"payment_method": "CASH"})
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

        # Others see nothing.
        auth(self.client, self.other_patient)
        self.assertEqual(self.client.get(self.url).data, [])
        self.assertEqual(self.client.get(reverse("invoice-detail", args=[invoice_id])).status_code, 404)
        auth(self.client, self.doctor.user)
        self.assertEqual(self.client.get(self.url).data, [])

    def test_appointment_shows_its_bill(self):
        invoice_id = self.create().data["id"]
        response = self.client.get(reverse("appointment-detail", args=[self.visit.pk]))
        self.assertEqual(response.data["invoice"], {"id": invoice_id, "status": "UNPAID"})

    def test_filters(self):
        self.create()
        self.create(appointment=None, patient=self.other_patient.pk)
        self.assertEqual(len(self.client.get(self.url, {"patient": self.patient.pk}).data), 1)
        self.assertEqual(len(self.client.get(self.url, {"status": "PAID"}).data), 0)
        today = timezone.localdate().isoformat()
        self.assertEqual(len(self.client.get(self.url, {"date_from": today, "date_to": today}).data), 2)

    def test_pdf_for_unpaid_and_paid(self):
        invoice_id = self.create(notes="Thank you <3 & get well").data["id"]
        pdf = reverse("invoice-pdf", args=[invoice_id])
        response = self.client.get(pdf)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.content.startswith(b"%PDF"))
        self.client.post(reverse("invoice-pay", args=[invoice_id]), {"payment_method": "CARD"})
        auth(self.client, self.patient)
        response = self.client.get(pdf)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("INV-", response["Content-Disposition"])

    def test_patient_with_bills_cannot_be_deleted(self):
        self.create()
        auth(self.client, self.admin)
        response = self.client.delete(reverse("patient-detail", args=[self.patient.pk]))
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertTrue(User.objects.filter(pk=self.patient.pk).exists())
        self.assertEqual(Invoice.objects.count(), 1)

    def test_paid_visit_cannot_be_cancelled(self):
        self.visit.status = S.CONFIRMED
        self.visit.save()
        invoice_id = self.create().data["id"]
        url = reverse("appointment-detail", args=[self.visit.pk])
        self.assertIn(S.CANCELLED, self.client.get(url).data["allowed_statuses"])
        self.client.post(reverse("invoice-pay", args=[invoice_id]), {"payment_method": "CASH"})
        self.assertNotIn(S.CANCELLED, self.client.get(url).data["allowed_statuses"])
        response = self.client.post(reverse("appointment-set-status", args=[self.visit.pk]), {"status": S.CANCELLED})
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
