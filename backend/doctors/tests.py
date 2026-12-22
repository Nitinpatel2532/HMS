from datetime import time, timedelta

from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import User
from appointments.models import Appointment
from departments.models import Department

from .models import DoctorProfile
from .testing import auth, make_doctor, make_user, next_weekday


class DoctorAdminTests(APITestCase):
    def setUp(self):
        self.admin = make_user("admin@example.com", User.Role.ADMIN)
        self.patient = make_user("p@example.com")
        self.department = Department.objects.get_or_create(name="Cardiology")[0]

    def payload(self, **extra):
        data = {
            "first_name": "Asha",
            "last_name": "Iyer",
            "email": "asha.doc@example.com",
            "phone": "9876543210",
            "department": self.department.pk,
            "qualification": "MBBS, MD",
            "experience_years": 8,
            "consultation_fee": "650.00",
            "slot_minutes": 20,
        }
        data.update(extra)
        return data

    def test_admin_creates_doctor_without_password(self):
        auth(self.client, self.admin)
        response = self.client.post(reverse("doctor-list"), self.payload(), format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        user = User.objects.get(email="asha.doc@example.com")
        self.assertEqual(user.role, User.Role.DOCTOR)
        self.assertFalse(user.has_usable_password())
        self.assertEqual(response.data["department"]["name"], "Cardiology")

    def test_patient_cannot_create_doctor(self):
        auth(self.client, self.patient)
        response = self.client.post(reverse("doctor-list"), self.payload(), format="json")
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_duplicate_email_rejected(self):
        auth(self.client, self.admin)
        response = self.client.post(reverse("doctor-list"), self.payload(email="P@example.com"), format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_contact_details_only_for_staff(self):
        make_doctor()
        public = self.client.get(reverse("doctor-list")).data[0]
        self.assertNotIn("email", public)
        auth(self.client, self.admin)
        staff = self.client.get(reverse("doctor-list")).data[0]
        self.assertEqual(staff["email"], "doc@example.com")

    def test_deactivated_doctor_hidden_and_cannot_log_in(self):
        doctor = make_doctor()
        auth(self.client, self.admin)
        response = self.client.patch(
            reverse("doctor-detail", args=[doctor.pk]), {"is_active": False}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        doctor.user.refresh_from_db()
        self.assertFalse(doctor.user.is_active)

        self.client.credentials()
        self.assertEqual(self.client.get(reverse("doctor-list")).data, [])

        auth(self.client, self.admin)
        everyone = self.client.get(reverse("doctor-list"), {"include_inactive": "1"}).data
        self.assertEqual(len(everyone), 1)

    def test_filter_by_department(self):
        make_doctor()
        other = Department.objects.get_or_create(name="Neurology")[0]
        make_doctor(email="neuro@example.com", department=other)
        response = self.client.get(reverse("doctor-list"), {"department": other.pk})
        self.assertEqual(len(response.data), 1)


class ScheduleTests(APITestCase):
    def setUp(self):
        self.doctor = make_doctor()
        self.other_doctor = make_doctor(email="other@example.com")
        self.url = reverse("doctor-schedule", args=[self.doctor.pk])

    def test_doctor_edits_own_schedule(self):
        auth(self.client, self.doctor.user)
        body = {
            "slot_minutes": 30,
            "availability": [
                {"weekday": 1, "start_time": "09:00", "end_time": "12:00"},
                {"weekday": 1, "start_time": "16:00", "end_time": "18:00"},
            ],
        }
        response = self.client.put(self.url, body, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        self.doctor.refresh_from_db()
        self.assertEqual(self.doctor.slot_minutes, 30)
        self.assertEqual(self.doctor.availability.count(), 2)

    def test_doctor_cannot_edit_someone_elses_schedule(self):
        auth(self.client, self.other_doctor.user)
        response = self.client.put(self.url, {"availability": []}, format="json")
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_overlapping_blocks_rejected(self):
        auth(self.client, self.doctor.user)
        body = {
            "availability": [
                {"weekday": 2, "start_time": "09:00", "end_time": "12:00"},
                {"weekday": 2, "start_time": "11:00", "end_time": "13:00"},
            ]
        }
        response = self.client.put(self.url, body, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_me_returns_own_profile(self):
        auth(self.client, self.doctor.user)
        response = self.client.get(reverse("doctor-me"))
        self.assertEqual(response.data["id"], self.doctor.pk)


class SlotTests(APITestCase):
    def setUp(self):
        self.doctor = make_doctor(hours=((0, 10, 11),))  # Monday 10:00-11:00, 15-minute slots
        self.monday = next_weekday(0)
        self.url = reverse("doctor-slots", args=[self.doctor.pk])

    def test_slots_follow_schedule(self):
        response = self.client.get(self.url, {"date": self.monday.isoformat()})
        self.assertEqual(response.data["slots"], ["10:00", "10:15", "10:30", "10:45"])

    def test_no_slots_on_days_off(self):
        tuesday = self.monday + timedelta(days=1)
        self.assertEqual(self.client.get(self.url, {"date": tuesday.isoformat()}).data["slots"], [])

    def test_past_dates_have_no_slots(self):
        past = self.monday - timedelta(days=7)
        if past < timezone.localdate():
            self.assertEqual(self.client.get(self.url, {"date": past.isoformat()}).data["slots"], [])

    def test_booked_slot_is_hidden_until_cancelled(self):
        patient = make_user("p@example.com")
        appointment = Appointment.objects.create(
            patient=patient,
            doctor=self.doctor,
            department=self.doctor.department,
            date=self.monday,
            start_time=time(10, 15),
            end_time=time(10, 30),
        )
        slots = self.client.get(self.url, {"date": self.monday.isoformat()}).data["slots"]
        self.assertNotIn("10:15", slots)

        appointment.status = Appointment.Status.CANCELLED
        appointment.save()
        slots = self.client.get(self.url, {"date": self.monday.isoformat()}).data["slots"]
        self.assertIn("10:15", slots)

    def test_bad_date(self):
        self.assertEqual(self.client.get(self.url, {"date": "tomorrow"}).status_code, 400)

    def test_inactive_doctor_has_no_slots(self):
        DoctorProfile.objects.filter(pk=self.doctor.pk).update(is_active=False)
        self.assertEqual(self.client.get(self.url, {"date": self.monday.isoformat()}).status_code, 404)
