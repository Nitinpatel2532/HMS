import logging
import secrets
from datetime import timedelta

import requests
from django.conf import settings
from django.utils import timezone

from .models import EmailOTP

logger = logging.getLogger(__name__)

BREVO_URL = "https://api.brevo.com/v3/smtp/email"


class OTPError(Exception):
    """Raised when an OTP cannot be verified. The message is safe to show to users."""


class EmailDeliveryError(Exception):
    """Raised when the OTP email could not be sent."""


def generate_code():
    return f"{secrets.randbelow(1_000_000):06d}"


def issue_otp(user, purpose):
    """Create a new OTP for the user, invalidate older ones, and email it."""
    EmailOTP.objects.filter(user=user, purpose=purpose, is_used=False).update(is_used=True)

    code = generate_code()
    otp = EmailOTP(
        user=user,
        purpose=purpose,
        expires_at=timezone.now() + timedelta(minutes=settings.OTP_EXPIRY_MINUTES),
    )
    otp.set_code(code)
    otp.save()

    send_otp_email(user, code, purpose)
    return otp


def verify_otp(user, purpose, code):
    """Check a code against the user's latest unused OTP. Marks it used on success."""
    otp = EmailOTP.objects.filter(user=user, purpose=purpose, is_used=False).first()
    if otp is None:
        raise OTPError("No active OTP. Please request a new one.")
    if otp.is_expired:
        raise OTPError("OTP has expired. Please request a new one.")
    if otp.attempts >= EmailOTP.MAX_ATTEMPTS:
        raise OTPError("Too many wrong attempts. Please request a new OTP.")

    if not otp.check_code(str(code).strip()):
        otp.attempts += 1
        otp.save(update_fields=["attempts"])
        raise OTPError("Invalid OTP.")

    otp.is_used = True
    otp.save(update_fields=["is_used"])
    return otp


def send_otp_email(user, code, purpose):
    if purpose == EmailOTP.Purpose.PASSWORD_RESET:
        subject = "Hopewell Hospital password reset code"
        intro = "Use this code to reset your password."
    else:
        subject = "Hopewell Hospital login code"
        intro = "Use this code to finish signing in."

    minutes = settings.OTP_EXPIRY_MINUTES

    if not settings.BREVO_API_KEY:
        if settings.DEBUG:
            # Local development without email: print the code to the server console.
            logger.warning("[DEV] OTP for %s (%s): %s", user.email, purpose, code)
            return
        raise EmailDeliveryError("Email service is not configured.")

    payload = {
        "sender": {"name": "Hopewell Hospital", "email": settings.DEFAULT_FROM_EMAIL},
        "to": [{"email": user.email, "name": user.first_name or user.email}],
        "subject": subject,
        "htmlContent": (
            f"<p>Hello {user.first_name or 'there'},</p>"
            f"<p>{intro}</p>"
            f"<p style='font-size:22px;letter-spacing:4px'><strong>{code}</strong></p>"
            f"<p>This code expires in {minutes} minutes. If you did not request it, ignore this email.</p>"
        ),
    }
    headers = {
        "accept": "application/json",
        "api-key": settings.BREVO_API_KEY,
        "content-type": "application/json",
    }

    try:
        response = requests.post(BREVO_URL, json=payload, headers=headers, timeout=10)
    except requests.RequestException as exc:
        logger.exception("Brevo request failed")
        raise EmailDeliveryError("Could not send email. Please try again.") from exc

    if response.status_code not in (200, 201, 202):
        logger.error("Brevo returned %s: %s", response.status_code, response.text)
        raise EmailDeliveryError("Could not send email. Please try again.")
