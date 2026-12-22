from django.core.management.base import BaseCommand

from appointments.notifications import send_due_reminders
from audit.log import Action, record


class Command(BaseCommand):
    help = "Email patients who have an appointment tomorrow (each only once)."

    def handle(self, *args, **options):
        sent, failed = send_due_reminders()
        record(None, Action.REMINDERS_SENT, f"Sent {sent} appointment reminders ({failed} failed)")
        self.stdout.write(f"Sent {sent} reminders, {failed} failed.")
