from datetime import date, time, timedelta

from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import User
from appointments.models import Appointment
from doctors.testing import auth, make_doctor, make_user

from .models import Consultation

S = Appointment.Status

NOTES = {
    "blood_pressure": "130/85",
    "pulse": 78,
    "temperature": "99.1",
    "weight": "72.5",
    "spo2": 98,
    "symptoms": "Chest pain on climbing stairs",
    "diagnosis": "Stable angina",
    "advice": "Avoid heavy exercise.\nLow salt diet.",
    "follow_up_date": None,
    "medicines": [
        {"medicine": "Aspirin 75 mg", "dosage": "0-0-1", "duration": "30 days", "instructions": "After food"},
        {"medicine": "Atorvastatin 20 mg", "dosage": "0-0-1", "duration": "30 days", "instructions": ""},
    ],
}


def make_appointment(doctor, patient, day, status_=S.CONFIRMED, start=time(10)):
    return Appointment.objects.create(
        patient=patient,
        doctor=doctor,
        department=doctor.department,
        date=day,
        start_time=start,
        end_time=time(start.hour, start.minute + 15),
        status=status_,
    )


class ConsultationTests(APITestCase):
    def setUp(self):
        self.doctor = make_doctor()
        self.other_doctor = make_doctor("doc2@example.com")
        self.patient = make_user("p@example.com", first_name="Asha", last_name="Rao")
        self.other_patient = make_user("o@example.com")
        self.reception = make_user("r@example.com", User.Role.RECEPTIONIST)
        self.admin = make_user("admin@example.com", User.Role.ADMIN)
        self.today = timezone.localdate()
        self.visit = make_appointment(self.doctor, self.patient, self.today)

    def url(self, name, appointment=None):
        return reverse(f"appointment-{name}", args=[(appointment or self.visit).pk])

    def save(self, user, appointment=None, **extra):
        auth(self.client, user)
        return self.client.put(self.url("consultation", appointment), {**NOTES, **extra}, format="json")

    def test_doctor_saves_notes_without_completing(self):
        response = self.save(self.doctor.user)
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        self.assertEqual(len(response.data["consultation"]["medicines"]), 2)
        self.visit.refresh_from_db()
        self.assertEqual(self.visit.status, S.CONFIRMED)

    def test_saving_again_replaces_medicines(self):
        self.save(self.doctor.user)
        response = self.save(self.doctor.user, medicines=[{"medicine": "Paracetamol 500 mg"}])
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        self.assertEqual(Consultation.objects.count(), 1)
        self.assertEqual(
            [m["medicine"] for m in response.data["consultation"]["medicines"]], ["Paracetamol 500 mg"]
        )

    def test_complete_marks_visit_completed(self):
        response = self.save(self.doctor.user, complete=True)
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        self.assertEqual(response.data["appointment"]["status"], S.COMPLETED)
        self.assertTrue(response.data["appointment"]["has_consultation"])

    def test_complete_needs_diagnosis(self):
        response = self.save(self.doctor.user, complete=True, diagnosis=" ")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("diagnosis", response.data)

    def test_invalid_values_rejected(self):
        for field, value in [("blood_pressure", "high"), ("pulse", 500), ("spo2", 120)]:
            response = self.save(self.doctor.user, **{field: value})
            self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST, field)
            self.assertIn(field, response.data)

    def test_medicine_name_required(self):
        response = self.save(self.doctor.user, medicines=[{"medicine": " ", "dosage": "1-0-1"}])
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_follow_up_must_be_after_visit(self):
        response = self.save(self.doctor.user, follow_up_date=self.today.isoformat())
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        response = self.save(self.doctor.user, follow_up_date=(self.today + timedelta(days=7)).isoformat())
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_only_the_visits_doctor_can_write(self):
        self.assertEqual(self.save(self.other_doctor.user).status_code, status.HTTP_404_NOT_FOUND)
        for user in (self.reception, self.admin):
            self.assertEqual(self.save(user).status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(self.save(self.patient).status_code, status.HTTP_403_FORBIDDEN)

    def test_cannot_write_before_visit_day_or_for_cancelled(self):
        future = make_appointment(self.doctor, self.patient, self.today + timedelta(days=3))
        self.assertEqual(self.save(self.doctor.user, future).status_code, status.HTTP_403_FORBIDDEN)
        cancelled = make_appointment(self.doctor, self.patient, self.today, S.CANCELLED, time(11))
        self.assertEqual(self.save(self.doctor.user, cancelled).status_code, status.HTTP_403_FORBIDDEN)

    def test_patient_sees_notes_only_after_completion(self):
        self.save(self.doctor.user)
        auth(self.client, self.patient)
        self.assertEqual(self.client.get(self.url("consultation")).status_code, status.HTTP_403_FORBIDDEN)

        self.save(self.doctor.user, complete=True)
        auth(self.client, self.patient)
        response = self.client.get(self.url("consultation"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["consultation"]["diagnosis"], "Stable angina")
        self.assertFalse(response.data["can_edit"])

    def test_other_patient_and_reception_cannot_read(self):
        self.save(self.doctor.user, complete=True)
        auth(self.client, self.other_patient)
        self.assertEqual(self.client.get(self.url("consultation")).status_code, status.HTTP_404_NOT_FOUND)
        auth(self.client, self.reception)
        self.assertEqual(self.client.get(self.url("consultation")).status_code, status.HTTP_403_FORBIDDEN)

    def test_get_before_notes_returns_empty(self):
        auth(self.client, self.doctor.user)
        response = self.client.get(self.url("consultation"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIsNone(response.data["consultation"])
        self.assertTrue(response.data["can_edit"])

    def test_history_lists_earlier_completed_visits(self):
        old = make_appointment(self.other_doctor, self.patient, self.today - timedelta(days=30), S.COMPLETED)
        Consultation.objects.create(appointment=old, diagnosis="Viral fever")
        make_appointment(self.other_doctor, self.other_patient, self.today - timedelta(days=10), S.COMPLETED)

        auth(self.client, self.doctor.user)
        response = self.client.get(self.url("history"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual([v["diagnosis"] for v in response.data], ["Viral fever"])

        auth(self.client, self.patient)
        self.assertEqual(self.client.get(self.url("history")).status_code, status.HTTP_403_FORBIDDEN)

    def test_prescription_pdf(self):
        self.save(self.doctor.user)
        auth(self.client, self.patient)
        self.assertEqual(self.client.get(self.url("prescription")).status_code, status.HTTP_403_FORBIDDEN)

        self.save(self.doctor.user, complete=True, follow_up_date=(self.today + timedelta(days=7)).isoformat())
        self.patient.date_of_birth = date(1990, 1, 1)
        self.patient.gender = "F"
        self.patient.save()
        auth(self.client, self.patient)
        response = self.client.get(self.url("prescription"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response["Content-Type"], "application/pdf")
        self.assertTrue(response.content.startswith(b"%PDF"))
        self.assertIn("attachment", response["Content-Disposition"])

    def test_pdf_handles_markup_characters(self):
        self.save(self.doctor.user, complete=True, diagnosis="BP <140 & sugar > 200", medicines=[])
        auth(self.client, self.doctor.user)
        response = self.client.get(self.url("prescription"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
