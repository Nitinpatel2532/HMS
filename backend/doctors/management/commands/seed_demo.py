from datetime import time

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from accounts.models import User
from departments.models import Department
from doctors.models import Availability, DoctorProfile

DOCTORS = [
    ("Rajiv", "Mehra", "Cardiology", "MBBS, MD, DM (Cardiology)", 15, 800, 15),
    ("Ananya", "Gupta", "Neurology", "MBBS, MD, DM (Neurology)", 12, 900, 20),
    ("Neha", "Sharma", "Orthopedics", "MBBS, MS (Ortho)", 18, 700, 15),
    ("Vikram", "Singh", "Pediatrics", "MBBS, MD (Pediatrics)", 10, 600, 15),
]

# Mon-Fri 10:00-13:00 and 17:00-19:00, Saturday morning only.
WEEKLY_HOURS = [(day, time(10), time(13)) for day in range(6)] + [
    (day, time(17), time(19)) for day in range(5)
]


def alias(base_email, tag):
    local, _, domain = base_email.partition("@")
    return f"{local}+{tag}@{domain}"


class Command(BaseCommand):
    help = (
        "Create demo doctors (with weekly schedules) and a receptionist. "
        "Emails are aliases of --email, e.g. you+dr-mehra@gmail.com, so OTPs reach your inbox."
    )

    def add_arguments(self, parser):
        parser.add_argument("--email", required=True, help="Your real email, used as the alias base")
        parser.add_argument("--password", default="Demo@12345", help="Password for every demo account")

    @transaction.atomic
    def handle(self, *args, **options):
        base = options["email"].strip().lower()
        if "@" not in base:
            raise CommandError("--email must be a valid email address")
        password = options["password"]

        for first, last, dept_name, qualification, years, fee, slot in DOCTORS:
            department, _ = Department.objects.get_or_create(name=dept_name)
            email = alias(base, f"dr-{last.lower()}")
            user, created = User.objects.get_or_create(
                email=email,
                defaults={"first_name": first, "last_name": last, "role": User.Role.DOCTOR},
            )
            if created:
                user.set_password(password)
                user.save()
            profile, _ = DoctorProfile.objects.get_or_create(
                user=user,
                defaults={
                    "department": department,
                    "qualification": qualification,
                    "experience_years": years,
                    "consultation_fee": fee,
                    "slot_minutes": slot,
                    "bio": f"Dr. {first} {last} has {years} years of experience in {dept_name.lower()}.",
                },
            )
            if not profile.availability.exists():
                Availability.objects.bulk_create(
                    Availability(doctor=profile, weekday=d, start_time=s, end_time=e)
                    for d, s, e in WEEKLY_HOURS
                )
            self.stdout.write(f"Doctor: {email}")

        email = alias(base, "reception")
        user, created = User.objects.get_or_create(
            email=email,
            defaults={"first_name": "Riya", "last_name": "Desk", "role": User.Role.RECEPTIONIST},
        )
        if created:
            user.set_password(password)
            user.save()
        self.stdout.write(f"Receptionist: {email}")
        self.stdout.write(self.style.SUCCESS(f"Done. Password for new accounts: {password}"))
