from django.conf import settings
from django.db import models
from django.db.models import Q

from departments.models import Department
from doctors.models import DoctorProfile


class Appointment(models.Model):
    class Status(models.TextChoices):
        BOOKED = "BOOKED", "Booked"
        CONFIRMED = "CONFIRMED", "Confirmed"
        COMPLETED = "COMPLETED", "Completed"
        CANCELLED = "CANCELLED", "Cancelled"

    ACTIVE_STATUSES = (Status.BOOKED, Status.CONFIRMED)

    patient = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="appointments"
    )
    doctor = models.ForeignKey(DoctorProfile, on_delete=models.PROTECT, related_name="appointments")
    # Stored so history stays correct if the doctor later moves department.
    department = models.ForeignKey(Department, on_delete=models.PROTECT, related_name="appointments")
    date = models.DateField()
    start_time = models.TimeField()
    end_time = models.TimeField()
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.BOOKED)
    reason = models.CharField(max_length=255, blank=True)
    # Set when the day-before reminder email goes out, so it is sent only once.
    reminder_sent_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["date", "start_time"]
        constraints = [
            # A doctor's slot can be held by only one active appointment.
            models.UniqueConstraint(
                fields=["doctor", "date", "start_time"],
                condition=~Q(status="CANCELLED"),
                name="unique_active_doctor_slot",
            ),
            # A patient cannot be in two places at once.
            models.UniqueConstraint(
                fields=["patient", "date", "start_time"],
                condition=~Q(status="CANCELLED"),
                name="unique_active_patient_slot",
            ),
        ]
        indexes = [models.Index(fields=["date", "status"])]

    def __str__(self):
        return f"{self.patient.email} with {self.doctor} on {self.date} {self.start_time:%H:%M}"
