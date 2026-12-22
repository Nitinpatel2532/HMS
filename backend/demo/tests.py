from datetime import time
from unittest.mock import patch

from django.test import override_settings
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import User
from appointments.models import Appointment
from audit.models import AuditLog
from billing.models import Invoice
from departments.models import Department
from doctors.models import DoctorProfile
from doctors.testing import auth, make_doctor, make_user
from labreports.models import LabReport

from .accounts import ROLE_ACCOUNTS
from .models import DemoState
from .seed import build_demo_data, ensure_fresh


class DemoLoginTests(APITestCase):
    def demo_login(self, role):
        response = self.client.post(reverse("demo-login"), {"role": role}, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {response.data['access']}")
        return response.data["user"]

    def test_info_lists_roles(self):
        data = self.client.get(reverse("demo-info")).data
        self.assertTrue(data["enabled"])
        self.assertEqual([r["value"] for r in data["roles"]], ["admin", "doctor", "reception", "patient"])

    @override_settings(DEMO_MODE=False)
    def test_demo_can_be_turned_off(self):
        self.assertFalse(self.client.get(reverse("demo-info")).data["enabled"])
        response = self.client.post(reverse("demo-login"), {"role": "admin"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_each_role_signs_in_without_otp_and_sees_data(self):
        for role, expected in (("admin", "ADMIN"), ("doctor", "DOCTOR"), ("reception", "RECEPTIONIST"), ("patient", "PATIENT")):
            user = self.demo_login(role)
            self.assertEqual(user["role"], expected)
            self.assertTrue(user["is_demo"])
            self.assertEqual(self.client.get(reverse("me")).status_code, status.HTTP_200_OK)
        # The data was built once, not once per sign-in.
        self.assertEqual(Appointment.objects.filter(patient__email="asha.verma@demo.hopewell.example").count(), 6)

    def test_demo_patient_has_history_reports_and_bills(self):
        self.demo_login("patient")
        visits = self.client.get(reverse("appointment-list")).data
        self.assertEqual(len(visits), 6)
        self.assertEqual(len(self.client.get(reverse("invoice-list")).data), 5)
        self.assertGreaterEqual(len(self.client.get(reverse("labreport-list")).data), 1)

    def test_unknown_role_rejected(self):
        response = self.client.post(reverse("demo-login"), {"role": "superuser"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_demo_accounts_cannot_use_password_login(self):
        self.demo_login("admin")
        response = self.client.post(
            reverse("login"), {"email": ROLE_ACCOUNTS["admin"]["email"], "password": ""}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        admin = User.objects.get(email=ROLE_ACCOUNTS["admin"]["email"])
        self.assertFalse(admin.has_usable_password())
        self.assertFalse(admin.is_staff)


class DemoIsolationTests(APITestCase):
    """Demo staff never see or change real patients, and cannot break shared settings."""

    def setUp(self):
        build_demo_data(seed=1)
        self.real_patient = make_user("real@example.com", first_name="Real", last_name="Person")
        self.real_doctor = make_doctor("realdoc@example.com", department=Department.objects.get(name="Cardiology"),
                                       hours=((d, 9, 10) for d in range(7)))
        self.real_visit = Appointment.objects.create(
            patient=self.real_patient, doctor=self.real_doctor, department=self.real_doctor.department,
            date=timezone.localdate(), start_time=time(9), end_time=time(9, 15), status="COMPLETED",
        )
        self.admin = User.objects.get(email=ROLE_ACCOUNTS["admin"]["email"])
        self.reception = User.objects.get(email=ROLE_ACCOUNTS["reception"]["email"])

    def test_lists_show_demo_patients_only(self):
        auth(self.client, self.admin)
        emails = [p["email"] for p in self.client.get(reverse("patient-list")).data]
        self.assertNotIn("real@example.com", emails)
        self.assertEqual(len(emails), 36)
        ids = [a["id"] for a in self.client.get(reverse("appointment-list"), {"patient": self.real_patient.pk}).data]
        self.assertEqual(ids, [])
        self.assertEqual(
            self.client.get(reverse("appointment-detail", args=[self.real_visit.pk])).status_code,
            status.HTTP_404_NOT_FOUND,
        )
        self.assertEqual(
            self.client.get(reverse("appointment-consultation", args=[self.real_visit.pk])).status_code,
            status.HTTP_404_NOT_FOUND,
        )
        response = self.client.get(reverse("labreport-list"), {"patient": self.real_patient.pk})
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_real_admin_still_sees_everyone(self):
        auth(self.client, make_user("boss@example.com", User.Role.ADMIN))
        self.assertEqual(len(self.client.get(reverse("patient-list")).data), 37)

    def test_demo_staff_cannot_book_or_bill_real_patients(self):
        auth(self.client, self.reception)
        doctor = DoctorProfile.objects.get(user__email="dr.mehra@demo.hopewell.example")
        response = self.client.post(
            reverse("appointment-list"),
            {"patient": self.real_patient.pk, "doctor": doctor.pk, "date": timezone.localdate().isoformat(), "start_time": "10:00"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("demo patients", str(response.data["patient"]))
        response = self.client.post(
            reverse("invoice-list"),
            {"patient": self.real_patient.pk, "items": [{"description": "X", "quantity": 1, "unit_price": "10"}]},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_patients_added_in_demo_are_demo_and_removed_on_rebuild(self):
        auth(self.client, self.reception)
        response = self.client.post(
            reverse("patient-list"),
            {"first_name": "Walk", "last_name": "In", "email": "walkin@example.com", "phone": "9876543210"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        self.assertTrue(User.objects.get(email="walkin@example.com").is_demo)
        build_demo_data(seed=2)
        self.assertFalse(User.objects.filter(email="walkin@example.com").exists())

    def test_blocked_changes(self):
        auth(self.client, self.admin)
        cardiology = Department.objects.get(name="Cardiology")
        checks = [
            self.client.delete(reverse("patient-detail", args=[User.objects.filter(is_demo=True, role="PATIENT").first().pk])),
            self.client.patch(reverse("department-detail", args=[cardiology.pk]), {"name": "Hacked"}, format="json"),
            self.client.post(reverse("department-list"), {"name": "New"}, format="json"),
            self.client.post(reverse("doctor-list"), {}, format="json"),
            self.client.patch(reverse("doctor-detail", args=[self.real_doctor.pk]), {"is_active": False}, format="json"),
            self.client.put(reverse("doctor-schedule", args=[self.real_doctor.pk]), {"availability": []}, format="json"),
            self.client.patch(reverse("me"), {"first_name": "X"}, format="json"),
        ]
        for response in checks:
            self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
            self.assertIn("demo", response.data["detail"].lower())
        cardiology.refresh_from_db()
        self.assertEqual(cardiology.name, "Cardiology")
        self.real_doctor.refresh_from_db()
        self.assertTrue(self.real_doctor.is_active)

    def test_demo_doctor_can_edit_own_schedule(self):
        doctor = DoctorProfile.objects.get(user__email="dr.mehra@demo.hopewell.example")
        auth(self.client, doctor.user)
        response = self.client.put(
            reverse("doctor-schedule", args=[doctor.pk]),
            {"availability": [{"weekday": 0, "start_time": "09:00", "end_time": "12:00"}]},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)

    def test_demo_admin_activity_log_shows_demo_only(self):
        AuditLog.objects.create(action=AuditLog.Action.LOGIN, summary="Signed in: boss@example.com")
        auth(self.client, self.admin)
        summaries = [e["summary"] for e in self.client.get(reverse("audit-log"), {"page_size": 100}).data["results"]]
        self.assertNotIn("Signed in: boss@example.com", summaries)

    def test_no_emails_for_demo_patients(self):
        auth(self.client, self.reception)
        patient = User.objects.get(email="asha.verma@demo.hopewell.example")
        doctor = DoctorProfile.objects.get(user__email="dr.khan@demo.hopewell.example")
        from doctors.slots import available_slots

        day = next(d for d in (timezone.localdate() + timezone.timedelta(days=i) for i in range(1, 8))
                   if available_slots(doctor, d))
        slot = available_slots(doctor, day)[0].strftime("%H:%M")
        with patch("appointments.notifications.send_email_later") as send:
            with self.captureOnCommitCallbacks(execute=True):
                response = self.client.post(
                    reverse("appointment-list"),
                    {"patient": patient.pk, "doctor": doctor.pk, "date": day.isoformat(), "start_time": slot},
                    format="json",
                )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        send.assert_not_called()


class DemoRebuildTests(APITestCase):
    def test_rebuild_keeps_real_data_and_replaces_demo_data(self):
        real = make_user("real@example.com")
        doctor = make_doctor()
        real_visit = Appointment.objects.create(
            patient=real, doctor=doctor, department=doctor.department, date=timezone.localdate(),
            start_time=time(10), end_time=time(10, 15),
        )
        first = build_demo_data(seed=1)
        demo_bills = Invoice.objects.filter(patient__is_demo=True).count()
        self.assertEqual(demo_bills, first["bills"])
        second = build_demo_data(seed=2)
        self.assertEqual(Invoice.objects.filter(patient__is_demo=True).count(), second["bills"])
        self.assertEqual(LabReport.objects.filter(patient__is_demo=True).count(), second["lab_reports"])
        self.assertTrue(Appointment.objects.filter(pk=real_visit.pk).exists())
        self.assertEqual(User.objects.filter(is_demo=True).count(), 2 + 8 + 36)

    def test_ensure_fresh_builds_once_a_day(self):
        self.assertTrue(ensure_fresh())
        self.assertFalse(ensure_fresh())
        DemoState.objects.update(seeded_at=timezone.now() - timezone.timedelta(days=1))
        self.assertTrue(ensure_fresh())

    def test_demo_has_visits_today_for_the_demo_doctor(self):
        build_demo_data(seed=3)
        today = Appointment.objects.filter(doctor__user__email="dr.mehra@demo.hopewell.example", date=timezone.localdate())
        self.assertGreaterEqual(today.count(), 3)
