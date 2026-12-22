"""Emails to patients about their appointments.

Booking and status emails are sent in the background after the change is saved
(see myhospital.emails.send_email_later). Reminders are sent by
send_due_reminders(), run once a day.
"""

from datetime import timedelta

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from myhospital.emails import EmailDeliveryError, html_page, send_email, send_email_later

from .models import Appointment

S = Appointment.Status


def _details(appointment):
    return [
        ("Doctor", f"Dr. {appointment.doctor.user.full_name}"),
        ("Department", appointment.department.name),
        ("Date", f"{appointment.date:%A, %d %B %Y}"),
        ("Time", f"{appointment.start_time:%I:%M %p}".lstrip("0")),
    ]


def _message(appointment, kind):
    patient = appointment.patient
    name = settings.HOSPITAL_NAME
    portal = f"{settings.FRONTEND_URL}/dashboard"
    if kind == "booked":
        if appointment.status == S.CONFIRMED:
            subject = f"Appointment confirmed · {name}"
            lines = ["Your appointment is confirmed."]
        else:
            subject = f"Appointment request received · {name}"
            lines = ["We have received your appointment request. We will email you once it is confirmed."]
    elif kind == "confirmed":
        subject = f"Appointment confirmed · {name}"
        lines = ["Your appointment has been confirmed."]
    elif kind == "cancelled":
        subject = f"Appointment cancelled · {name}"
        lines = ["Your appointment has been cancelled. You can book a new time from your account."]
    else:  # reminder
        subject = f"Reminder: your appointment tomorrow · {name}"
        lines = ["This is a reminder of your appointment tomorrow. Please arrive 10 minutes early."]
    lines.append(f"See your appointments at {portal}")
    return patient.email, patient.first_name, subject, html_page(patient.first_name, lines, _details(appointment))


def notify(appointment, kind):
    """Queue an email for `kind`: booked, confirmed or cancelled."""
    if appointment.patient.is_demo:
        return  # demo patients have no real inbox
    to_email, to_name, subject, html = _message(appointment, kind)
    send_email_later(to_email, to_name, subject, html, text_for_console=f"(appointment {appointment.pk})")


STATUS_EMAILS = {S.CONFIRMED: "confirmed", S.CANCELLED: "cancelled"}


def notify_status(appointment):
    kind = STATUS_EMAILS.get(appointment.status)
    if kind:
        notify(appointment, kind)


def send_due_reminders(today=None):
    """Email every patient with an active appointment tomorrow, once.
    Returns (sent, failed)."""
    today = today or timezone.localdate()
    tomorrow = today + timedelta(days=1)
    due = Appointment.objects.select_related("patient", "doctor__user", "department").filter(
        date=tomorrow, status__in=Appointment.ACTIVE_STATUSES, reminder_sent_at__isnull=True, patient__is_demo=False
    )
    sent = failed = 0
    for appointment in due:
        # Claim the row first so two overlapping runs cannot both send it.
        with transaction.atomic():
            claimed = Appointment.objects.filter(pk=appointment.pk, reminder_sent_at__isnull=True).update(
                reminder_sent_at=timezone.now()
            )
        if not claimed:
            continue
        try:
            send_email(*_message(appointment, "reminder"), text_for_console=f"(reminder {appointment.pk})")
            sent += 1
        except EmailDeliveryError:
            Appointment.objects.filter(pk=appointment.pk).update(reminder_sent_at=None)
            failed += 1
    return sent, failed
