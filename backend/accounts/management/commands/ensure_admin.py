import os

from django.core.management.base import BaseCommand

from accounts.models import User


class Command(BaseCommand):
    help = (
        "Create the admin from DJANGO_SUPERUSER_EMAIL / DJANGO_SUPERUSER_PASSWORD, "
        "or reset that account's password to DJANGO_SUPERUSER_PASSWORD if it exists. "
        "Run on every deploy so the password set on the host always works."
    )

    def handle(self, *args, **options):
        email = os.environ.get("DJANGO_SUPERUSER_EMAIL", "").strip().lower()
        password = os.environ.get("DJANGO_SUPERUSER_PASSWORD", "")
        if not email or not password:
            self.stdout.write("ensure_admin: DJANGO_SUPERUSER_EMAIL or PASSWORD not set, skipped.")
            return

        user = User.objects.filter(email__iexact=email).first()
        if user is None:
            User.objects.create_superuser(
                email=email,
                password=password,
                first_name=os.environ.get("DJANGO_SUPERUSER_FIRST_NAME", "Admin"),
                last_name=os.environ.get("DJANGO_SUPERUSER_LAST_NAME", ""),
                is_email_verified=True,
            )
            self.stdout.write(f"ensure_admin: created admin {email}.")
            return

        user.set_password(password)
        user.role = User.Role.ADMIN
        user.is_staff = True
        user.is_superuser = True
        user.is_active = True
        user.is_email_verified = True
        user.save()
        self.stdout.write(f"ensure_admin: password updated for {email}.")
