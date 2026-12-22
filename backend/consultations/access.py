"""Who may see or write a visit's medical notes."""

from django.utils import timezone

from accounts.models import User
from appointments.models import Appointment


def can_view(appointment, user):
    if user.role == User.Role.ADMIN:
        return True
    if user.role == User.Role.DOCTOR:
        return appointment.doctor.user_id == user.pk
    if user.role == User.Role.PATIENT:
        # Patients see the notes once the visit is finished, not while the doctor is writing.
        return (
            appointment.patient_id == user.pk
            and appointment.status == Appointment.Status.COMPLETED
        )
    return False  # Reception handles bookings, not medical records.


def can_edit(appointment, user):
    return (
        user.role == User.Role.DOCTOR
        and appointment.doctor.user_id == user.pk
        and appointment.status != Appointment.Status.CANCELLED
        and appointment.date <= timezone.localdate()
    )


def can_see_history(appointment, user):
    if user.role == User.Role.ADMIN:
        return True
    return user.role == User.Role.DOCTOR and appointment.doctor.user_id == user.pk
