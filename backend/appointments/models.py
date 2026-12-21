from django.conf import settings
from django.db import models


class Department(models.TextChoices):
    """Fixed list for now. Phase 2 moves departments into a table managed by Admin."""

    CARDIOLOGY = "Cardiology"
    NEUROLOGY = "Neurology"
    ORTHOPEDICS = "Orthopedics"
    PEDIATRICS = "Pediatrics"
    GYNECOLOGY = "Gynecology"
    DERMATOLOGY = "Dermatology"
    UROLOGY = "Urology"
    ENT = "ENT"
    RADIOLOGY = "Radiology"
    EMERGENCY_MEDICINE = "Emergency Medicine"
    GENERAL_SURGERY = "General Surgery"
    NEPHROLOGY = "Nephrology"
    GASTROENTEROLOGY = "Gastroenterology"
    PULMONOLOGY = "Pulmonology"
    OPHTHALMOLOGY = "Ophthalmology"
    PSYCHIATRY = "Psychiatry"
    PATHOLOGY = "Pathology"
    DENTISTRY = "Dentistry"
    PHYSIOTHERAPY = "Physiotherapy / Rehabilitation"
    OBSTETRICS = "Obstetrics"
    ENDOCRINOLOGY = "Endocrinology"


class BloodGroup(models.TextChoices):
    A_POS = "A+", "A+ (A Positive)"
    A_NEG = "A-", "A- (A Negative)"
    B_POS = "B+", "B+ (B Positive)"
    B_NEG = "B-", "B- (B Negative)"
    AB_POS = "AB+", "AB+ (AB Positive)"
    AB_NEG = "AB-", "AB- (AB Negative)"
    O_POS = "O+", "O+ (O Positive)"
    O_NEG = "O-", "O- (O Negative)"


class Appointment(models.Model):
    patient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="appointments",
        limit_choices_to={"role": "PATIENT"},
    )
    date = models.DateField()
    department = models.CharField(max_length=64, choices=Department.choices)
    blood_group = models.CharField(max_length=3, choices=BloodGroup.choices)
    address = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-date", "-created_at"]

    def __str__(self):
        return f"{self.patient.email} - {self.department} on {self.date}"
