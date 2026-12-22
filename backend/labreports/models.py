from django.conf import settings
from django.db import models

from appointments.models import Appointment


class LabReport(models.Model):
    """A report file (PDF or image) for a patient.

    The file is stored in the database: Render's free plan has no lasting disk, and
    reports are small (5 MB at most).
    """

    patient = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="lab_reports"
    )
    appointment = models.ForeignKey(
        Appointment, on_delete=models.SET_NULL, null=True, blank=True, related_name="lab_reports"
    )
    title = models.CharField(max_length=120)
    report_date = models.DateField()
    notes = models.CharField(max_length=255, blank=True)

    file_name = models.CharField(max_length=150)
    content_type = models.CharField(max_length=50)
    size = models.PositiveIntegerField()
    data = models.BinaryField()

    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="+"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-report_date", "-created_at"]

    def __str__(self):
        return f"{self.title} ({self.patient})"
