import logging
import secrets
from datetime import timedelta
from html import escape

from django.conf import settings
from django.utils import timezone

from myhospital.emails import send_email

from .models import EmailOTP

logger = logging.getLogger(__name__)


class OTPError(Exception):
    """Raised when an OTP cannot be verified. The message is safe to show to users."""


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
        subject = f"{settings.HOSPITAL_NAME} password reset code"
        intro = "Use this code to reset your password."
    else:
        subject = f"{settings.HOSPITAL_NAME} login code"
        intro = "Use this code to finish signing in."

    if not settings.BREVO_API_KEY and settings.DEBUG:
        # Local development without email: print the code to the server console.
        logger.warning("[DEV] OTP for %s (%s): %s", user.email, purpose, code)
        return

    minutes = settings.OTP_EXPIRY_MINUTES
    html = (
        f"<p>Hello {escape(user.first_name or 'there')},</p>"
        f"<p>{intro}</p>"
        f"<p style='font-size:22px;letter-spacing:4px'><strong>{code}</strong></p>"
        f"<p>This code expires in {minutes} minutes. If you did not request it, ignore this email.</p>"
    )
    send_email(user.email, user.first_name, subject, html)
