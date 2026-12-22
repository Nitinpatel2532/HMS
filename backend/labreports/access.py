"""Who may see, add or remove a patient's lab reports."""

from accounts.models import User
from appointments.models import Appointment


def doctor_treats(doctor_user, patient_id):
    """True if this doctor has (or had) a visit with the patient."""
    return (
        Appointment.objects.filter(doctor__user=doctor_user, patient_id=patient_id)
        .exclude(status=Appointment.Status.CANCELLED)
        .exists()
    )


def can_list(user, patient_id):
    if user.role in (User.Role.ADMIN, User.Role.RECEPTIONIST):
        # Demo staff stay inside the demo.
        return not user.is_demo or User.objects.filter(pk=patient_id, is_demo=True).exists()
    if user.role == User.Role.PATIENT:
        return user.pk == patient_id
    return user.role == User.Role.DOCTOR and doctor_treats(user, patient_id)


def can_upload(user, patient_id):
    return can_list(user, patient_id)


def can_download(user, report):
    # Reception files reports from the lab but does not open them.
    if user.role == User.Role.RECEPTIONIST:
        return False
    return can_list(user, report.patient_id)


def can_delete(user, report):
    return user.role == User.Role.ADMIN or report.uploaded_by_id == user.pk
