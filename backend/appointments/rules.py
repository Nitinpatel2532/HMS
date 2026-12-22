"""Who may move an appointment to which status."""

from datetime import datetime

from django.utils import timezone

from accounts.models import User

from .models import Appointment

S = Appointment.Status

NEXT_STATUSES = {
    S.BOOKED: {S.CONFIRMED, S.CANCELLED},
    S.CONFIRMED: {S.COMPLETED, S.CANCELLED},
}

ROLE_STATUSES = {
    User.Role.ADMIN: {S.CONFIRMED, S.COMPLETED, S.CANCELLED},
    User.Role.DOCTOR: {S.CONFIRMED, S.COMPLETED, S.CANCELLED},
    User.Role.RECEPTIONIST: {S.CONFIRMED, S.CANCELLED},
    User.Role.PATIENT: {S.CANCELLED},
}


def starts_at(appointment):
    naive = datetime.combine(appointment.date, appointment.start_time)
    return timezone.make_aware(naive, timezone.get_current_timezone())


def allowed_statuses(appointment, user):
    """The statuses this user may set on this appointment right now."""
    if user.role == User.Role.PATIENT and appointment.patient_id != user.pk:
        return []
    if user.role == User.Role.DOCTOR and appointment.doctor.user_id != user.pk:
        return []

    options = NEXT_STATUSES.get(appointment.status, set()) & ROLE_STATUSES.get(user.role, set())

    in_future = starts_at(appointment) > timezone.now()
    if user.role == User.Role.PATIENT and not in_future:
        options = set()  # Patients can only cancel before the visit.
    if S.COMPLETED in options and appointment.date > timezone.localdate():
        options.discard(S.COMPLETED)  # A visit cannot be completed before its day.
    if S.CANCELLED in options and any(i.status == "PAID" for i in appointment.invoices.all()):
        options.discard(S.CANCELLED)  # Paid visits are not cancelled; refunds are handled offline.

    order = [S.CONFIRMED, S.COMPLETED, S.CANCELLED]
    return [s for s in order if s in options]
