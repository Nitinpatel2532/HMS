from datetime import time, timedelta

from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import User
from appointments.models import Appointment
from doctors.testing import auth, make_doctor, make_user

from .models import LabReport

PDF = b"%PDF-1.4\n% test report\n"
PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 20


def pdf_file(name="cbc.pdf", content=PDF, content_type="application/pdf"):
    return SimpleUploadedFile(name, content, content_type=content_type)


class LabReportTests(APITestCase):
    def setUp(self):
        self.doctor = make_doctor()
        self.stranger_doctor = make_doctor("doc2@example.com")
        self.patient = make_user("p@example.com")
        self.other_patient = make_user("o@example.com")
        self.reception = make_user("r@example.com", User.Role.RECEPTIONIST)
        self.admin = make_user("admin@example.com", User.Role.ADMIN)
        Appointment.objects.create(
            patient=self.patient,
            doctor=self.doctor,
            department=self.doctor.department,
            date=timezone.localdate(),
            start_time=time(10),
            end_time=time(10, 15),
        )
        self.url = reverse("labreport-list")

    def upload(self, user, **data):
        auth(self.client, user)
        payload = {
            "patient": self.patient.pk,
            "title": "Complete blood count",
            "report_date": timezone.localdate().isoformat(),
            "file": pdf_file(),
        }
        payload.update(data)
        payload = {k: v for k, v in payload.items() if v is not None}
        return self.client.post(self.url, payload, format="multipart")

    def test_reception_uploads_but_cannot_open(self):
        response = self.upload(self.reception)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        self.assertFalse(response.data["can_download"])
        report = LabReport.objects.get()
        self.assertEqual(bytes(report.data), PDF)
        self.assertEqual(report.content_type, "application/pdf")
        file_url = reverse("labreport-file", args=[report.pk])
        self.assertEqual(self.client.get(file_url).status_code, status.HTTP_403_FORBIDDEN)

        auth(self.client, self.patient)
        response = self.client.get(file_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.content, PDF)
        self.assertEqual(response["Content-Type"], "application/pdf")

    def test_patient_uploads_own_report_and_sees_list(self):
        response = self.upload(self.patient, patient=self.other_patient.pk, file=pdf_file("x.png", PNG, "image/png"))
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        self.assertEqual(LabReport.objects.get().patient, self.patient)  # always their own
        response = self.client.get(self.url)
        self.assertEqual(len(response.data), 1)
        self.assertNotIn("data", response.data[0])
        self.assertTrue(response.data[0]["can_delete"])

    def test_doctor_only_for_own_patients(self):
        self.assertEqual(self.upload(self.doctor.user).status_code, status.HTTP_201_CREATED)
        response = self.upload(self.stranger_doctor.user)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        auth(self.client, self.stranger_doctor.user)
        self.assertEqual(self.client.get(self.url, {"patient": self.patient.pk}).status_code, 403)
        auth(self.client, self.doctor.user)
        self.assertEqual(len(self.client.get(self.url, {"patient": self.patient.pk}).data), 1)

    def test_other_patient_cannot_see(self):
        self.upload(self.reception)
        report = LabReport.objects.get()
        auth(self.client, self.other_patient)
        self.assertEqual(self.client.get(self.url).data, [])
        self.assertEqual(self.client.get(reverse("labreport-file", args=[report.pk])).status_code, 404)

    def test_rejects_bad_files(self):
        response = self.upload(self.reception, file=pdf_file("evil.pdf", b"MZ\x90\x00 not a pdf"))
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("file", response.data)
        response = self.upload(self.reception, file=pdf_file("a.exe", b"MZ", "application/octet-stream"))
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        big = PDF + b"0" * (5 * 1024 * 1024)
        response = self.upload(self.reception, file=pdf_file("big.pdf", big))
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_future_date_rejected(self):
        future = (timezone.localdate() + timedelta(days=1)).isoformat()
        response = self.upload(self.reception, report_date=future)
        self.assertIn("report_date", response.data)

    def test_staff_must_choose_patient(self):
        response = self.upload(self.reception, patient=None)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("patient", response.data)

    def test_delete_by_uploader_or_admin(self):
        self.upload(self.reception)
        report = LabReport.objects.get()
        detail = reverse("labreport-detail", args=[report.pk])
        auth(self.client, self.patient)
        self.assertEqual(self.client.delete(detail).status_code, status.HTTP_403_FORBIDDEN)
        auth(self.client, self.admin)
        self.assertEqual(self.client.delete(detail).status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(LabReport.objects.exists())
