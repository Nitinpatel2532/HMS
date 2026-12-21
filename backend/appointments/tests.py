from datetime import timedelta

from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import User
from accounts.views import tokens_for

from .models import Appointment

PASSWORD = "Str0ng-Pass!42"


class AppointmentApiTests(APITestCase):
    def setUp(self):
        self.patient = User.objects.create_user(email="p@example.com", password=PASSWORD)
        self.other = User.objects.create_user(email="o@example.com", password=PASSWORD)
        self.admin = User.objects.create_superuser(email="admin@example.com", password=PASSWORD)
        self.tomorrow = (timezone.localdate() + timedelta(days=1)).isoformat()

    def auth(self, user):
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens_for(user)['access']}")

    def payload(self, **overrides):
        data = {
            "date": self.tomorrow,
            "department": "Cardiology",
            "blood_group": "O+",
            "address": "12 MG Road, Bhopal",
        }
        data.update(overrides)
        return data

    def test_anonymous_cannot_book(self):
        response = self.client.post(reverse("appointment-list"), self.payload(), format="json")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_patient_books_for_self_only(self):
        self.auth(self.patient)
        response = self.client.post(
            reverse("appointment-list"), self.payload(patient=self.other.pk), format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        appointment = Appointment.objects.get()
        self.assertEqual(appointment.patient, self.patient)

    def test_past_date_rejected(self):
        self.auth(self.patient)
        yesterday = (timezone.localdate() - timedelta(days=1)).isoformat()
        response = self.client.post(reverse("appointment-list"), self.payload(date=yesterday), format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_unknown_department_rejected(self):
        self.auth(self.patient)
        response = self.client.post(
            reverse("appointment-list"), self.payload(department="Oncology"), format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_patient_sees_only_own_appointments(self):
        Appointment.objects.create(patient=self.patient, **self.payload())
        Appointment.objects.create(patient=self.other, **self.payload())

        self.auth(self.patient)
        response = self.client.get(reverse("appointment-list"))
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["patient_email"], "p@example.com")

        self.auth(self.admin)
        response = self.client.get(reverse("appointment-list"))
        self.assertEqual(len(response.data), 2)

    def test_admin_cannot_book_as_patient(self):
        self.auth(self.admin)
        response = self.client.post(reverse("appointment-list"), self.payload(), format="json")
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_options_are_public(self):
        response = self.client.get(reverse("appointment-options"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data["departments"]), 21)
