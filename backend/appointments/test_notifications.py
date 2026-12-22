from datetime import time, timedelta
from io import StringIO
from unittest.mock import patch

from django.core.management import call_command
from django.test import override_settings
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import User
from audit.models import AuditLog
from doctors.testing import auth, make_doctor, make_user, next_weekday
from myhospital.emails import EmailDeliveryError

from .models import Appointment
from .notifications import send_due_reminders

S = Appointment.Status


@override_settings(EMAIL_SEND_INLINE=True)
class AppointmentEmailTests(APITestCase):
    def setUp(self):
        self.doctor = make_doctor()
        self.patient = make_user("p@example.com", first_name="Asha")
        self.reception = make_user("r@example.com", User.Role.RECEPTIONIST)
        patcher = patch("myhospital.emails.send_email")
        self.send = patcher.start()
        self.addCleanup(patcher.stop)

    def subjects(self):
        return [c.args[2] for c in self.send.call_args_list]

    def book(self, user, **extra):
        auth(self.client, user)
        data = {"doctor": self.doctor.pk, "date": next_weekday(0).isoformat(), "start_time": "10:00", **extra}
        with self.captureOnCommitCallbacks(execute=True):
            return self.client.post(reverse("appointment-list"), data, format="json")

    def set_status(self, user, appointment_id, new_status):
        auth(self.client, user)
        with self.captureOnCommitCallbacks(execute=True):
            return self.client.post(
                reverse("appointment-set-status", args=[appointment_id]), {"status": new_status}, format="json"
            )

    def test_patient_booking_sends_request_received(self):
        response = self.book(self.patient)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(len(self.send.call_args_list), 1)
        to_email, to_name, subject, html = self.send.call_args.args
        self.assertEqual(to_email, "p@example.com")
        self.assertIn("request received", subject)
        self.assertIn("Dr. Raj Mehra", html)
        self.assertIn("Cardiology", html)

    def test_staff_booking_is_confirmed_straight_away(self):
        self.book(self.reception, patient=self.patient.pk)
        self.assertIn("Appointment confirmed", self.subjects()[0])

    def test_confirm_and_cancel_send_emails(self):
        appointment_id = self.book(self.patient).data["id"]
        self.set_status(self.reception, appointment_id, S.CONFIRMED)
        self.set_status(self.reception, appointment_id, S.CANCELLED)
        self.assertEqual(len(self.subjects()), 3)
        self.assertIn("confirmed", self.subjects()[1])
        self.assertIn("cancelled", self.subjects()[2])

    def test_failed_email_does_not_break_booking(self):
        self.send.side_effect = EmailDeliveryError("down")
        response = self.book(self.patient)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Appointment.objects.count(), 1)

    def test_names_are_escaped_in_email(self):
        self.patient.first_name = "<b>Asha</b>"
        self.patient.save()
        self.book(self.patient)
        html = self.send.call_args.args[3]
        self.assertNotIn("<b>Asha</b>", html)
        self.assertIn("&lt;b&gt;Asha&lt;/b&gt;", html)


class ReminderTests(APITestCase):
    def setUp(self):
        self.doctor = make_doctor()
        self.patient = make_user("p@example.com")
        self.tomorrow = timezone.localdate() + timedelta(days=1)
        patcher = patch("appointments.notifications.send_email")
        self.send = patcher.start()
        self.addCleanup(patcher.stop)

    def visit(self, day, start, status_value=S.CONFIRMED):
        return Appointment.objects.create(
            patient=self.patient, doctor=self.doctor, department=self.doctor.department,
            date=day, start_time=time(start), end_time=time(start, 15), status=status_value,
        )

    def test_reminds_only_active_visits_tomorrow_and_only_once(self):
        due = self.visit(self.tomorrow, 10)
        self.visit(self.tomorrow, 11, S.CANCELLED)
        self.visit(self.tomorrow + timedelta(days=1), 10)
        self.visit(timezone.localdate(), 12)

        call_command("send_reminders", stdout=StringIO())
        self.assertEqual(self.send.call_count, 1)
        self.assertIn("Reminder", self.send.call_args.args[2])
        due.refresh_from_db()
        self.assertIsNotNone(due.reminder_sent_at)

        call_command("send_reminders", stdout=StringIO())
        self.assertEqual(self.send.call_count, 1)
        self.assertEqual(AuditLog.objects.filter(action=AuditLog.Action.REMINDERS_SENT).count(), 2)

    def test_failed_reminder_is_retried_next_run(self):
        due = self.visit(self.tomorrow, 10)
        self.send.side_effect = EmailDeliveryError("down")
        self.assertEqual(send_due_reminders(), (0, 1))
        due.refresh_from_db()
        self.assertIsNone(due.reminder_sent_at)
        self.send.side_effect = None
        self.assertEqual(send_due_reminders(), (1, 0))

    @override_settings(CRON_SECRET="s3cret-value")
    def test_endpoint_needs_the_secret(self):
        self.visit(self.tomorrow, 10)
        url = reverse("send-reminders")
        self.assertEqual(self.client.post(url).status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(self.client.post(url, HTTP_X_CRON_SECRET="wrong").status_code, status.HTTP_403_FORBIDDEN)
        response = self.client.post(url, HTTP_X_CRON_SECRET="s3cret-value")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data, {"sent": 1, "failed": 0})

    @override_settings(CRON_SECRET="")
    def test_endpoint_is_off_without_a_secret(self):
        response = self.client.post(reverse("send-reminders"), HTTP_X_CRON_SECRET="")
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
