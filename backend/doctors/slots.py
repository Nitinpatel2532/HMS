from datetime import datetime, timedelta

from django.utils import timezone

MAX_DAYS_AHEAD = 60


def booking_window():
    today = timezone.localdate()
    return today, today + timedelta(days=MAX_DAYS_AHEAD)


def all_slots(doctor, date):
    """Every slot start time in the doctor's schedule for this date, ignoring bookings."""
    step = timedelta(minutes=doctor.slot_minutes)
    starts = []
    for block in doctor.availability.filter(weekday=date.weekday()):
        current = datetime.combine(date, block.start_time)
        block_end = datetime.combine(date, block.end_time)
        while current + step <= block_end:
            starts.append(current.time())
            current += step
    return sorted(set(starts))


def available_slots(doctor, date):
    """Slot start times a patient can still book on this date."""
    first_day, last_day = booking_window()
    if not doctor.is_active or not doctor.user.is_active or date < first_day or date > last_day:
        return []

    from appointments.models import Appointment

    taken = set(
        doctor.appointments.filter(date=date, status__in=Appointment.ACTIVE_STATUSES).values_list(
            "start_time", flat=True
        )
    )
    slots = [s for s in all_slots(doctor, date) if s not in taken]

    if date == first_day:
        now = timezone.localtime().time()
        slots = [s for s in slots if s > now]
    return slots


def slot_end(doctor, date, start_time):
    return (datetime.combine(date, start_time) + timedelta(minutes=doctor.slot_minutes)).time()
