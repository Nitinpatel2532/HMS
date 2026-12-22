from datetime import time
from unittest.mock import patch

from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import User
from appointments.models import Appointment
from doctors.testing import PASSWORD, auth, make_doctor, make_user, next_weekday

from .models import AuditLog

A = AuditLog.Action


class ActivityLogTests(APITestCase):
    def setUp(self):
        self.admin = make_user("admin@example.com", User.Role.ADMIN)
        self.reception = make_user("r@example.com", User.Role.RECEPTIONIST, first_name="Riya")
        self.doctor = make_doctor()
        self.patient = make_user("p@example.com", first_name="Asha", last_name="Rao")

    def actions(self):
        return list(AuditLog.objects.order_by("id").values_list("action", flat=True))

    def test_failed_and_successful_sign_in_are_logged(self):
        self.client.post(reverse("login"), {"email": "p@example.com", "password": "wrong"}, format="json")
        entry = AuditLog.objects.get()
        self.assertEqual(entry.action, A.LOGIN_FAILED)
        self.assertIsNone(entry.actor)
        self.assertEqual(entry.actor_email, "p@example.com")

        sent = []
        with patch("accounts.otp.send_otp_email", side_effect=lambda u, c, p: sent.append(c)):
            self.client.post(reverse("login"), {"email": "p@example.com", "password": PASSWORD}, format="json")
        self.client.post(reverse("verify-otp"), {"email": "p@example.com", "otp": sent[-1]}, format="json")
        last = AuditLog.objects.order_by("-id").first()
        self.assertEqual(last.action, A.LOGIN)
        self.assertEqual(last.actor, self.patient)
        self.assertEqual(last.actor_role, User.Role.PATIENT)

    def test_booking_status_and_billing_are_logged(self):
        auth(self.client, self.reception)
        monday = next_weekday(0)
        response = self.client.post(
            reverse("appointment-list"),
            {"patient": self.patient.pk, "doctor": self.doctor.pk, "date": monday.isoformat(), "start_time": "10:00"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        visit_id = response.data["id"]
        self.client.post(reverse("appointment-set-status", args=[visit_id]), {"status": "CANCELLED"}, format="json")
        self.assertEqual(self.actions(), [A.APPOINTMENT_BOOKED, A.APPOINTMENT_STATUS])
        entry = AuditLog.objects.get(action=A.APPOINTMENT_BOOKED)
        self.assertEqual(entry.actor, self.reception)
        self.assertEqual(entry.target_type, "appointment")
        self.assertEqual(entry.target_id, str(visit_id))
        self.assertIn("Asha Rao", entry.summary)

        visit = Appointment.objects.create(
            patient=self.patient, doctor=self.doctor, department=self.doctor.department,
            date=timezone.localdate(), start_time=time(9), end_time=time(9, 15), status="COMPLETED",
        )
        bill = self.client.post(
            reverse("invoice-list"),
            {"appointment": visit.pk, "items": [{"description": "Consultation", "quantity": 1, "unit_price": "500"}]},
            format="json",
        ).data
        self.client.post(reverse("invoice-pay", args=[bill["id"]]), {"payment_method": "UPI"}, format="json")
        self.assertEqual(self.actions()[-2:], [A.INVOICE_CREATED, A.INVOICE_PAID])
        self.assertIn("UPI", AuditLog.objects.get(action=A.INVOICE_PAID).summary)

    def test_deleted_patient_entry_keeps_reading_correctly(self):
        auth(self.client, self.admin)
        response = self.client.delete(reverse("patient-detail", args=[self.patient.pk]))
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        entry = AuditLog.objects.get(action=A.PATIENT_DELETED)
        self.assertIn("p@example.com", entry.summary)
        self.assertEqual(entry.actor_email, "admin@example.com")

    def test_only_admin_can_read_log(self):
        url = reverse("audit-log")
        for user in (self.reception, self.patient, self.doctor.user):
            auth(self.client, user)
            self.assertEqual(self.client.get(url).status_code, status.HTTP_403_FORBIDDEN)
        auth(self.client, self.admin)
        self.assertEqual(self.client.get(url).status_code, status.HTTP_200_OK)

    def test_log_is_paged_newest_first_and_filterable(self):
        for i in range(30):
            AuditLog.objects.create(action=A.INVOICE_PAID, summary=f"Payment {i}", actor=self.reception,
                                    actor_email=self.reception.email)
        AuditLog.objects.create(action=A.LOGIN, summary="Signed in: admin", actor=self.admin)
        auth(self.client, self.admin)
        url = reverse("audit-log")

        page = self.client.get(url).data
        self.assertEqual(page["count"], 31)
        self.assertEqual(len(page["results"]), 25)
        self.assertEqual(page["results"][0]["summary"], "Signed in: admin")
        self.assertEqual(page["results"][0]["action_label"], "Signed in")

        self.assertEqual(self.client.get(url, {"group": "auth"}).data["count"], 1)
        self.assertEqual(self.client.get(url, {"search": "Payment 7"}).data["count"], 1)
        self.assertEqual(self.client.get(url, {"search": "riya"}).data["count"], 30)
        self.assertEqual(self.client.get(url, {"page": 2}).data["results"][-1]["summary"], "Payment 0")

    def test_log_cannot_be_written_through_api(self):
        auth(self.client, self.admin)
        response = self.client.post(reverse("audit-log"), {"summary": "x"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)
