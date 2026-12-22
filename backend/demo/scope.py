"""Keep demo staff inside the demo: they see and act on demo patients only."""

from accounts.models import User

STAFF = (User.Role.ADMIN, User.Role.RECEPTIONIST)


def is_demo_staff(user):
    return bool(getattr(user, "is_demo", False) and user.role in STAFF)


def demo_scoped(queryset, user, patient_field="patient"):
    """Narrow a queryset to demo patients when `user` is demo staff."""
    if is_demo_staff(user):
        lookup = f"{patient_field}__is_demo" if patient_field else "is_demo"
        return queryset.filter(**{lookup: True})
    return queryset


def patient_allowed(user, patient):
    """Demo staff may only pick demo patients."""
    return not is_demo_staff(user) or patient.is_demo
