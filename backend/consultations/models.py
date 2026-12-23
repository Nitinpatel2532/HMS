from decimal import Decimal

from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

from appointments.models import Appointment


class Consultation(models.Model):
    """What the doctor notes during a visit. One per appointment."""

    appointment = models.OneToOneField(
        Appointment, on_delete=models.CASCADE, related_name="consultation"
    )

    # Vitals (all optional)
    blood_pressure = models.CharField(max_length=15, blank=True, help_text="e.g. 120/80")
    pulse = models.PositiveSmallIntegerField(
        null=True, blank=True, validators=[MinValueValidator(20), MaxValueValidator(250)]
    )
    temperature = models.DecimalField(
        max_digits=4,
        decimal_places=1,
        null=True,
        blank=True,
        validators=[MinValueValidator(90), MaxValueValidator(110)],
        help_text="°F",
    )
    weight = models.DecimalField(
        max_digits=5,
        decimal_places=1,
        null=True,
        blank=True,
        validators=[MinValueValidator(Decimal("0.5")), MaxValueValidator(400)],
        help_text="kg",
    )
    spo2 = models.PositiveSmallIntegerField(
        null=True, blank=True, validators=[MinValueValidator(50), MaxValueValidator(100)]
    )

    symptoms = models.TextField(blank=True)
    diagnosis = models.TextField(blank=True)
    advice = models.TextField(blank=True)
    follow_up_date = models.DateField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Consultation for {self.appointment}"


class PrescriptionItem(models.Model):
    consultation = models.ForeignKey(
        Consultation, on_delete=models.CASCADE, related_name="medicines"
    )
    medicine = models.CharField(max_length=120)
    dosage = models.CharField(max_length=40, blank=True, help_text="e.g. 1-0-1")
    duration = models.CharField(max_length=40, blank=True, help_text="e.g. 5 days")
    instructions = models.CharField(max_length=120, blank=True, help_text="e.g. After food")
    position = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["position", "id"]

    def __str__(self):
        return self.medicine
