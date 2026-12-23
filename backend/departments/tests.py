from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import User
from doctors.testing import auth, make_doctor, make_user

from .models import Department


class DepartmentApiTests(APITestCase):
    def setUp(self):
        self.admin = make_user("admin@example.com", User.Role.ADMIN)
        self.patient = make_user("p@example.com")
        Department.objects.all().delete()
        self.active = Department.objects.create(name="Cardiology")
        self.inactive = Department.objects.create(name="Old Wing", is_active=False)

    def test_public_sees_only_active(self):
        response = self.client.get(reverse("department-list"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual([d["name"] for d in response.data], ["Cardiology"])

    def test_admin_sees_all(self):
        auth(self.client, self.admin)
        response = self.client.get(reverse("department-list"))
        self.assertEqual(len(response.data), 2)

    def test_patient_cannot_create(self):
        auth(self.client, self.patient)
        response = self.client.post(reverse("department-list"), {"name": "ENT"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_admin_creates_and_duplicate_is_rejected(self):
        auth(self.client, self.admin)
        response = self.client.post(reverse("department-list"), {"name": "ENT"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        response = self.client.post(reverse("department-list"), {"name": "ent"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_cannot_delete_department_with_doctors(self):
        make_doctor(department=self.active)
        auth(self.client, self.admin)
        response = self.client.delete(reverse("department-detail", args=[self.active.pk]))
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        response = self.client.delete(reverse("department-detail", args=[self.inactive.pk]))
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)


class DepartmentOrderingTests(APITestCase):
    def test_list_is_sorted_by_name(self):
        names = [d["name"] for d in self.client.get("/api/departments/").json()]
        self.assertEqual(names, sorted(names, key=str.lower))
