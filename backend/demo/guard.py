"""Limits on what demo accounts may change, checked in one place.

Demo users sign in through the public demo, so anyone can be one. They can try
nearly everything (book, confirm, write notes, bill, upload reports), but not
delete things or change settings that every visitor shares.
"""

import re

from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import SAFE_METHODS
from rest_framework_simplejwt.authentication import JWTAuthentication

DOCTOR_PATH = re.compile(r"^/api/doctors/(\d+)/(schedule/)?$")

MESSAGES = {
    "delete": "Deleting is turned off in the demo, so it keeps working for the next visitor.",
    "settings": "Departments and doctor accounts cannot be changed in the demo.",
    "profile": "Profile changes are turned off for demo accounts.",
}


def demo_block_reason(user, method, path):
    """Why a demo user may not make this request, or None if they may."""
    if not getattr(user, "is_demo", False) or method in SAFE_METHODS:
        return None
    if method == "DELETE":
        return MESSAGES["delete"]
    if path.startswith("/api/departments/"):
        return MESSAGES["settings"]
    if path == "/api/auth/me/":
        return MESSAGES["profile"]
    if path == "/api/doctors/":
        return MESSAGES["settings"]
    match = DOCTOR_PATH.match(path)
    if match:
        from doctors.models import DoctorProfile

        if not DoctorProfile.objects.filter(pk=match.group(1), user__is_demo=True).exists():
            return MESSAGES["settings"]
    return None


class DemoAwareJWTAuthentication(JWTAuthentication):
    """JWT sign-in, plus the demo limits above."""

    def authenticate(self, request):
        result = super().authenticate(request)
        if result is not None:
            reason = demo_block_reason(result[0], request.method, request.path)
            if reason:
                raise PermissionDenied(reason)
        return result
