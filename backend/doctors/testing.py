"""Small helpers shared by the Phase 2 API tests."""

from datetime import time, timedelta

from django.utils import timezone

from accounts.models import User
from accounts.views import tokens_for
from departments.models import Department
from doctors.models import Availability, DoctorProfile

PASSWORD = "Str0ng-Pass!42"


def next_weekday(weekday):
    """The next date (after today) that falls on this weekday (0 = Monday)."""
    day = timezone.localdate() + timedelta(days=1)
    while day.weekday() != weekday:
        day += timedelta(days=1)
    return day


def make_user(email, role=User.Role.PATIENT, **extra):
    if role == User.Role.ADMIN:
        return User.objects.create_superuser(email=email, password=PASSWORD, **extra)
    return User.objects.create_user(email=email, password=PASSWORD, role=role, **extra)


def make_doctor(email="doc@example.com", department=None, slot_minutes=15, hours=((0, 10, 11),)):
    department = department or Department.objects.get_or_create(name="Cardiology")[0]
    user = make_user(email, User.Role.DOCTOR, first_name="Raj", last_name="Mehra")
    doctor = DoctorProfile.objects.create(
        user=user, department=department, slot_minutes=slot_minutes, consultation_fee=500
    )
    for weekday, start, end in hours:
        Availability.objects.create(
            doctor=doctor, weekday=weekday, start_time=time(start), end_time=time(end)
        )
    return doctor


def auth(client, user):
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens_for(user)['access']}")
