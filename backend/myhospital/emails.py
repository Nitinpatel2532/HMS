"""Sending email through the Brevo API.

Without BREVO_API_KEY and with DEBUG on, emails are written to the server
console instead, so local development needs no email account.
"""

import logging
import threading
from html import escape

import requests
from django.conf import settings
from django.db import transaction

logger = logging.getLogger(__name__)

BREVO_URL = "https://api.brevo.com/v3/smtp/email"


class EmailDeliveryError(Exception):
    """Raised when an email could not be sent. The message is safe to show to users."""


def send_email(to_email, to_name, subject, html, text_for_console=""):
    if not settings.BREVO_API_KEY:
        if settings.DEBUG:
            logger.warning("[DEV] Email to %s: %s %s", to_email, subject, text_for_console)
            return
        raise EmailDeliveryError("Email service is not configured.")

    payload = {
        "sender": {"name": settings.HOSPITAL_NAME, "email": settings.DEFAULT_FROM_EMAIL},
        "to": [{"email": to_email, "name": to_name or to_email}],
        "subject": subject,
        "htmlContent": html,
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


def send_email_later(*args, **kwargs):
    """Send after the current transaction commits, in a background thread, so a
    slow or failing email never delays or breaks the request. Failures are logged."""

    def worker():
        try:
            send_email(*args, **kwargs)
        except EmailDeliveryError:
            logger.warning("Notification email to %s was not sent", args[0] if args else "?")

    def start():
        if getattr(settings, "EMAIL_SEND_INLINE", False):
            worker()
        else:
            threading.Thread(target=worker, daemon=True).start()

    transaction.on_commit(start)


def html_page(greeting_name, paragraphs, rows=None):
    """A small, plain HTML email body. All values are escaped."""
    parts = [f"<p>Hello {escape(greeting_name or 'there')},</p>"]
    parts += [f"<p>{escape(p)}</p>" for p in paragraphs]
    if rows:
        cells = "".join(
            f"<tr><td style='padding:4px 12px 4px 0;color:#555'>{escape(k)}</td>"
            f"<td style='padding:4px 0'><strong>{escape(str(v))}</strong></td></tr>"
            for k, v in rows
        )
        parts.append(f"<table style='border-collapse:collapse'>{cells}</table>")
    parts.append(
        f"<p style='color:#777;font-size:12px'>{escape(settings.HOSPITAL_NAME)} · "
        f"{escape(settings.HOSPITAL_ADDRESS)} · {escape(settings.HOSPITAL_PHONE)}</p>"
    )
    return "".join(parts)
