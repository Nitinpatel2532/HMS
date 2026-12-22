from datetime import time
from unittest.mock import patch

from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import User
from doctors.testing import auth, make_doctor, make_user, next_weekday

from .models import Appointment

S = Appointment.Status


class BookingTests(APITestCase):
    def setUp(self):
        self.doctor = make_doctor(hours=((0, 10, 11),))  # Monday 10:00-11:00, 15-minute slots
        self.monday = next_weekday(0)
        self.patient = make_user("p@example.com")
        self.other_patient = make_user("o@example.com")
        self.url = reverse("appointment-list")

    def book(self, user, **overrides):
        auth(self.client, user)
        data = {"doctor": self.doctor.pk, "date": self.monday.isoformat(), "start_time": "10:15"}
        data.update(overrides)
        return self.client.post(self.url, data, format="json")

    def test_anonymous_cannot_book(self):
        response = self.client.post(self.url, {}, format="json")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_patient_books_free_slot(self):
        response = self.book(self.patient, reason="Chest pain")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        self.assertEqual(response.data["end_time"], "10:30")
        self.assertEqual(response.data["status"], S.BOOKED)
        self.assertEqual(response.data["department_name"], "Cardiology")
        self.assertEqual(response.data["allowed_statuses"], [S.CANCELLED])
        appointment = Appointment.objects.get()
        self.assertEqual(appointment.patient, self.patient)

    def test_same_slot_cannot_be_booked_twice(self):
        self.assertEqual(self.book(self.patient).status_code, status.HTTP_201_CREATED)
        response = self.book(self.other_patient)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("start_time", response.data)

    def test_database_blocks_race_condition(self):
        """Even if two requests pass the availability check, only one is saved."""
        self.assertEqual(self.book(self.patient).status_code, status.HTTP_201_CREATED)
        with patch("appointments.serializers.available_slots", return_value=[time(10, 15)]):
            response = self.book(self.other_patient)
        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
        self.assertEqual(Appointment.objects.count(), 1)

    def test_time_outside_schedule_rejected(self):
        response = self.book(self.patient, start_time="10:10")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        response = self.book(self.patient, start_time="15:00")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_past_date_rejected(self):
        response = self.book(self.patient, date="2020-01-06")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("date", response.data)

    def test_cancelled_slot_can_be_rebooked(self):
        self.book(self.patient)
        Appointment.objects.update(status=S.CANCELLED)
        self.assertEqual(self.book(self.other_patient).status_code, status.HTTP_201_CREATED)

    def test_admin_must_name_a_patient(self):
        admin = make_user("admin@example.com", User.Role.ADMIN)
        response = self.book(admin)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("patient", response.data)


class VisibilityTests(APITestCase):
    def setUp(self):
        self.doctor = make_doctor()
        self.other_doctor = make_doctor(email="other@example.com")
        self.patient = make_user("p@example.com")
        self.other_patient = make_user("o@example.com")
        day = next_weekday(0)
        for patient, doctor, hour in [
            (self.patient, self.doctor, 10),
            (self.other_patient, self.other_doctor, 11),
        ]:
            Appointment.objects.create(
                patient=patient, doctor=doctor, department=doctor.department,
                date=day, start_time=time(hour), end_time=time(hour, 15),
            )

    def count_for(self, user):
        auth(self.client, user)
        return len(self.client.get(reverse("appointment-list")).data)

    def test_each_role_sees_the_right_appointments(self):
        self.assertEqual(self.count_for(self.patient), 1)
        self.assertEqual(self.count_for(self.doctor.user), 1)
        self.assertEqual(self.count_for(make_user("r@example.com", User.Role.RECEPTIONIST)), 2)
        self.assertEqual(self.count_for(make_user("a@example.com", User.Role.ADMIN)), 2)

    def test_filters(self):
        auth(self.client, make_user("a@example.com", User.Role.ADMIN))
        url = reverse("appointment-list")
        self.assertEqual(len(self.client.get(url, {"doctor": self.doctor.pk}).data), 1)
        self.assertEqual(len(self.client.get(url, {"scope": "upcoming"}).data), 2)
        self.assertEqual(len(self.client.get(url, {"scope": "past"}).data), 0)
        self.assertEqual(len(self.client.get(url, {"status": "CANCELLED"}).data), 0)


class StatusFlowTests(APITestCase):
    def setUp(self):
        self.doctor = make_doctor()
        self.patient = make_user("p@example.com")
        self.receptionist = make_user("r@example.com", User.Role.RECEPTIONIST)
        self.future = self.make(next_weekday(0))

    def make(self, day, status_=S.BOOKED, hour=10):
        return Appointment.objects.create(
            patient=self.patient, doctor=self.doctor, department=self.doctor.department,
            date=day, start_time=time(hour), end_time=time(hour, 15), status=status_,
        )

    def set_status(self, user, appointment, new_status):
        auth(self.client, user)
        return self.client.post(
            reverse("appointment-set-status", args=[appointment.pk]), {"status": new_status}, format="json"
        )

    def test_patient_can_cancel_own_future_visit(self):
        response = self.set_status(self.patient, self.future, S.CANCELLED)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["status"], S.CANCELLED)
        self.assertEqual(response.data["allowed_statuses"], [])

    def test_patient_cannot_confirm(self):
        response = self.set_status(self.patient, self.future, S.CONFIRMED)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_other_patient_cannot_see_or_cancel(self):
        response = self.set_status(make_user("x@example.com"), self.future, S.CANCELLED)
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_receptionist_confirms_but_cannot_complete(self):
        response = self.set_status(self.receptionist, self.future, S.CONFIRMED)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.future.refresh_from_db()
        response = self.set_status(self.receptionist, self.future, S.COMPLETED)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_doctor_completes_todays_confirmed_visit(self):
        today = self.make(timezone.localdate(), S.CONFIRMED, hour=9)
        response = self.set_status(self.doctor.user, today, S.COMPLETED)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_future_visit_cannot_be_completed(self):
        self.future.status = S.CONFIRMED
        self.future.save()
        response = self.set_status(self.doctor.user, self.future, S.COMPLETED)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_booked_cannot_jump_to_completed(self):
        today = self.make(timezone.localdate(), hour=8)
        response = self.set_status(self.doctor.user, today, S.COMPLETED)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_other_doctor_cannot_change_it(self):
        other = make_doctor(email="other@example.com")
        response = self.set_status(other.user, self.future, S.CONFIRMED)
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_cancelled_is_final(self):
        self.future.status = S.CANCELLED
        self.future.save()
        admin = make_user("a@example.com", User.Role.ADMIN)
        response = self.set_status(admin, self.future, S.CONFIRMED)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)


class StaffBookingTests(APITestCase):
    """Reception and admin book on behalf of a patient."""

    def setUp(self):
        self.doctor = make_doctor(hours=((0, 10, 11),))
        self.monday = next_weekday(0)
        self.patient = make_user("p@example.com")
        self.reception = make_user("r@example.com", User.Role.RECEPTIONIST)
        self.url = reverse("appointment-list")

    def book(self, user, **data):
        auth(self.client, user)
        payload = {"doctor": self.doctor.pk, "date": self.monday.isoformat(), "start_time": "10:00"}
        payload.update(data)
        return self.client.post(self.url, payload, format="json")

    def test_reception_books_for_patient_and_it_starts_confirmed(self):
        response = self.book(self.reception, patient=self.patient.pk)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        self.assertEqual(response.data["status"], S.CONFIRMED)
        self.assertEqual(Appointment.objects.get().patient, self.patient)

    def test_reception_must_choose_patient(self):
        response = self.book(self.reception)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("patient", response.data)

    def test_cannot_book_for_non_patient(self):
        response = self.book(self.reception, patient=self.reception.pk)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_patient_cannot_book_for_someone_else(self):
        other = make_user("o@example.com")
        response = self.book(other, patient=self.patient.pk)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Appointment.objects.get().patient, other)

    def test_doctor_cannot_book(self):
        response = self.book(self.doctor.user, patient=self.patient.pk)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_staff_can_filter_by_patient(self):
        self.book(self.reception, patient=self.patient.pk)
        other = make_user("o@example.com")
        self.book(self.reception, patient=other.pk, start_time="10:15")
        response = self.client.get(self.url, {"patient": self.patient.pk})
        self.assertEqual([a["patient"] for a in response.data], [self.patient.pk])
