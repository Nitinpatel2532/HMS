from datetime import timedelta
from unittest.mock import patch

from django.test import override_settings
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from .models import EmailOTP, User

PASSWORD = "Str0ng-Pass!42"


def capture_otps():
    """Patch the email sender and collect (email, code, purpose) tuples."""
    sent = []

    def fake_send(user, code, purpose):
        sent.append((user.email, code, purpose))

    return sent, patch("accounts.otp.send_otp_email", side_effect=fake_send)


@override_settings(BREVO_API_KEY="")
class AuthFlowTests(APITestCase):
    def setUp(self):
        self.sent, patcher = capture_otps()
        patcher.start()
        self.addCleanup(patcher.stop)

    def register(self, email="asha@example.com"):
        return self.client.post(
            reverse("register"),
            {
                "first_name": "Asha",
                "last_name": "Rao",
                "email": email,
                "phone": "9876543210",
                "password": PASSWORD,
            },
            format="json",
        )

    def test_register_hashes_password_and_sends_otp(self):
        response = self.register()
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(response.data["otp_required"])
        self.assertNotIn("access", response.data)

        user = User.objects.get(email="asha@example.com")
        self.assertEqual(user.role, User.Role.PATIENT)
        self.assertNotEqual(user.password, PASSWORD)
        self.assertTrue(user.check_password(PASSWORD))
        self.assertEqual(len(self.sent), 1)

    def test_register_rejects_duplicate_email_case_insensitive(self):
        self.register()
        response = self.register(email="ASHA@example.com")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(response.data["email"], ["An account with this email already exists."])

    def test_register_rejects_weak_password(self):
        response = self.client.post(
            reverse("register"),
            {"first_name": "A", "last_name": "B", "email": "a@b.com", "phone": "9876543210", "password": "123"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_login_needs_otp_before_tokens(self):
        User.objects.create_user(email="p@example.com", password=PASSWORD, first_name="P")

        response = self.client.post(
            reverse("login"), {"email": "p@example.com", "password": PASSWORD}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data["otp_required"])
        self.assertNotIn("access", response.data)
        self.assertNotIn("password", response.data)

        code = self.sent[-1][1]
        response = self.client.post(
            reverse("verify-otp"), {"email": "p@example.com", "otp": code}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("access", response.data)
        self.assertIn("refresh", response.data)
        self.assertEqual(response.data["user"]["role"], User.Role.PATIENT)
        self.assertNotIn("password", response.data["user"])

        # The same code cannot be used twice.
        response = self.client.post(
            reverse("verify-otp"), {"email": "p@example.com", "otp": code}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_login_wrong_password(self):
        User.objects.create_user(email="p@example.com", password=PASSWORD)
        response = self.client.post(
            reverse("login"), {"email": "p@example.com", "password": "wrong"}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(self.sent, [])

    def test_otp_locks_after_too_many_wrong_attempts(self):
        User.objects.create_user(email="p@example.com", password=PASSWORD)
        self.client.post(reverse("login"), {"email": "p@example.com", "password": PASSWORD}, format="json")
        code = self.sent[-1][1]
        wrong = "000000" if code != "000000" else "111111"

        for _ in range(EmailOTP.MAX_ATTEMPTS):
            self.client.post(reverse("verify-otp"), {"email": "p@example.com", "otp": wrong}, format="json")

        response = self.client.post(
            reverse("verify-otp"), {"email": "p@example.com", "otp": code}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_expired_otp_is_rejected(self):
        User.objects.create_user(email="p@example.com", password=PASSWORD)
        self.client.post(reverse("login"), {"email": "p@example.com", "password": PASSWORD}, format="json")
        EmailOTP.objects.update(expires_at=timezone.now() - timedelta(seconds=1))

        response = self.client.post(
            reverse("verify-otp"), {"email": "p@example.com", "otp": self.sent[-1][1]}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_new_otp_invalidates_old_one(self):
        User.objects.create_user(email="p@example.com", password=PASSWORD)
        for _ in range(2):
            self.client.post(reverse("login"), {"email": "p@example.com", "password": PASSWORD}, format="json")
        old_code, new_code = self.sent[0][1], self.sent[1][1]
        if old_code != new_code:
            response = self.client.post(
                reverse("verify-otp"), {"email": "p@example.com", "otp": old_code}, format="json"
            )
            self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        response = self.client.post(
            reverse("verify-otp"), {"email": "p@example.com", "otp": new_code}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_forgot_and_reset_password(self):
        User.objects.create_user(email="p@example.com", password=PASSWORD)

        response = self.client.post(reverse("password-forgot"), {"email": "p@example.com"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        code = self.sent[-1][1]
        self.assertEqual(self.sent[-1][2], EmailOTP.Purpose.PASSWORD_RESET)

        # A reset code cannot be used to log in.
        response = self.client.post(
            reverse("verify-otp"), {"email": "p@example.com", "otp": code}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

        new_password = "An0ther-Pass!77"
        response = self.client.post(
            reverse("password-reset"),
            {"email": "p@example.com", "otp": code, "new_password": new_password},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(User.objects.get(email="p@example.com").check_password(new_password))

    def test_forgot_password_does_not_reveal_unknown_email(self):
        response = self.client.post(reverse("password-forgot"), {"email": "nobody@example.com"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(self.sent, [])


class TokenTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(email="p@example.com", password=PASSWORD, first_name="P")

    def login_tokens(self):
        from .views import tokens_for

        return tokens_for(self.user)

    def test_me_requires_token(self):
        self.assertEqual(self.client.get(reverse("me")).status_code, status.HTTP_401_UNAUTHORIZED)

        tokens = self.login_tokens()
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")
        response = self.client.get(reverse("me"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["email"], "p@example.com")

    def test_me_cannot_change_role(self):
        tokens = self.login_tokens()
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")
        response = self.client.patch(reverse("me"), {"role": "ADMIN", "first_name": "New"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.user.refresh_from_db()
        self.assertEqual(self.user.role, User.Role.PATIENT)
        self.assertEqual(self.user.first_name, "New")

    def test_refresh_and_logout(self):
        tokens = self.login_tokens()
        response = self.client.post(reverse("token-refresh"), {"refresh": tokens["refresh"]}, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        new_refresh = response.data["refresh"]

        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {response.data['access']}")
        response = self.client.post(reverse("logout"), {"refresh": new_refresh}, format="json")
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

        response = self.client.post(reverse("token-refresh"), {"refresh": new_refresh}, format="json")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class PatientAdminApiTests(APITestCase):
    def setUp(self):
        from .views import tokens_for

        self.tokens_for = tokens_for
        self.patient = User.objects.create_user(email="p@example.com", password=PASSWORD)
        self.admin = User.objects.create_superuser(email="admin@example.com", password=PASSWORD)
        self.receptionist = User.objects.create_user(
            email="r@example.com", password=PASSWORD, role=User.Role.RECEPTIONIST
        )

    def auth(self, user):
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {self.tokens_for(user)['access']}")

    def test_anonymous_cannot_list_patients(self):
        response = self.client.get(reverse("patient-list"))
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_patient_cannot_list_patients(self):
        self.auth(self.patient)
        response = self.client.get(reverse("patient-list"))
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_admin_lists_patients_without_passwords(self):
        self.auth(self.admin)
        response = self.client.get(reverse("patient-list"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual([p["email"] for p in response.data], ["p@example.com"])
        self.assertNotIn("password", response.data[0])

    def test_receptionist_can_list_but_not_delete(self):
        self.auth(self.receptionist)
        self.assertEqual(self.client.get(reverse("patient-list")).status_code, status.HTTP_200_OK)
        response = self.client.delete(reverse("patient-detail", args=[self.patient.pk]))
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_admin_can_delete_patient(self):
        self.auth(self.admin)
        response = self.client.delete(reverse("patient-detail", args=[self.patient.pk]))
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(User.objects.filter(pk=self.patient.pk).exists())

    def walk_in(self, **overrides):
        data = {
            "first_name": "Sunita",
            "last_name": "Verma",
            "email": "Sunita@Example.com",
            "phone": "9876500000",
            "gender": "F",
            "date_of_birth": "1980-05-20",
        }
        data.update(overrides)
        return self.client.post(reverse("patient-list"), data, format="json")

    def test_receptionist_adds_walk_in_patient(self):
        self.auth(self.receptionist)
        response = self.walk_in(role="ADMIN")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        user = User.objects.get(email="sunita@example.com")
        self.assertEqual(user.role, User.Role.PATIENT)  # role in the request is ignored
        self.assertFalse(user.has_usable_password())  # set later with "Forgot password"
        self.assertEqual(response.data["gender"], "F")
        self.assertIsInstance(response.data["age"], int)

    def test_walk_in_email_must_be_unique(self):
        self.auth(self.receptionist)
        response = self.walk_in(email="P@example.com")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("email", response.data)

    def test_patient_cannot_add_patients(self):
        self.auth(self.patient)
        self.assertEqual(self.walk_in().status_code, status.HTTP_403_FORBIDDEN)

    def test_date_of_birth_cannot_be_in_future(self):
        self.auth(self.receptionist)
        future = (timezone.localdate() + timedelta(days=2)).isoformat()
        response = self.walk_in(date_of_birth=future)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("date_of_birth", response.data)


class EnsureAdminCommandTests(APITestCase):
    def run_command(self, **env):
        from io import StringIO

        from django.core.management import call_command

        out = StringIO()
        with patch.dict("os.environ", env, clear=False):
            call_command("ensure_admin", stdout=out)
        return out.getvalue()

    def test_creates_admin_when_missing(self):
        out = self.run_command(DJANGO_SUPERUSER_EMAIL="Boss@Example.com", DJANGO_SUPERUSER_PASSWORD="New@Pass123")
        self.assertIn("created", out)
        user = User.objects.get(email="boss@example.com")
        self.assertTrue(user.is_superuser and user.is_staff)
        self.assertEqual(user.role, User.Role.ADMIN)
        self.assertTrue(user.check_password("New@Pass123"))

    def test_resets_password_of_existing_admin(self):
        User.objects.create_superuser(email="boss@example.com", password="Old@Pass123", first_name="A", last_name="B")
        out = self.run_command(DJANGO_SUPERUSER_EMAIL="boss@example.com", DJANGO_SUPERUSER_PASSWORD="New@Pass123")
        self.assertIn("updated", out)
        self.assertEqual(User.objects.filter(email="boss@example.com").count(), 1)
        self.assertTrue(User.objects.get(email="boss@example.com").check_password("New@Pass123"))

    def test_skips_without_env(self):
        with patch.dict("os.environ", {}, clear=False):
            import os

            os.environ.pop("DJANGO_SUPERUSER_EMAIL", None)
            os.environ.pop("DJANGO_SUPERUSER_PASSWORD", None)
            out = self.run_command()
        self.assertIn("skipped", out)
        self.assertFalse(User.objects.filter(is_superuser=True).exists())
