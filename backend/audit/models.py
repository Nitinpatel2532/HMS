from django.conf import settings
from django.db import models


class AuditLog(models.Model):
    """One line in the activity log: who did what, to what, and when.

    The actor's email and role are copied in, so the line still reads correctly
    after the account is deleted.
    """

    class Action(models.TextChoices):
        LOGIN = "auth.login", "Signed in"
        LOGIN_FAILED = "auth.login_failed", "Failed sign-in"
        PASSWORD_RESET = "auth.password_reset", "Reset password"
        PATIENT_CREATED = "patient.created", "Added patient"
        PATIENT_DELETED = "patient.deleted", "Deleted patient"
        APPOINTMENT_BOOKED = "appointment.booked", "Booked appointment"
        APPOINTMENT_STATUS = "appointment.status", "Changed appointment"
        CONSULTATION_SAVED = "consultation.saved", "Saved visit notes"
        INVOICE_CREATED = "invoice.created", "Created bill"
        INVOICE_UPDATED = "invoice.updated", "Edited bill"
        INVOICE_PAID = "invoice.paid", "Took payment"
        INVOICE_CANCELLED = "invoice.cancelled", "Cancelled bill"
        REPORT_UPLOADED = "report.uploaded", "Uploaded lab report"
        REPORT_DELETED = "report.deleted", "Deleted lab report"
        DOCTOR_SAVED = "doctor.saved", "Saved doctor"
        SCHEDULE_SAVED = "doctor.schedule", "Changed doctor hours"
        DEPARTMENT_SAVED = "department.saved", "Saved department"
        DEPARTMENT_DELETED = "department.deleted", "Deleted department"
        REMINDERS_SENT = "system.reminders", "Sent reminders"

    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="audit_logs",
    )
    actor_email = models.CharField(max_length=254, blank=True)
    actor_role = models.CharField(max_length=20, blank=True)
    action = models.CharField(max_length=40, choices=Action.choices)
    target_type = models.CharField(max_length=40, blank=True)
    target_id = models.CharField(max_length=40, blank=True)
    summary = models.CharField(max_length=255)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        indexes = [models.Index(fields=["action", "created_at"])]

    def __str__(self):
        return f"{self.created_at:%Y-%m-%d %H:%M} {self.actor_email or 'system'}: {self.summary}"
