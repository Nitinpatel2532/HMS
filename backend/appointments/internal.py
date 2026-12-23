import hmac

from django.conf import settings
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from audit.log import Action, record

from .notifications import send_due_reminders


@extend_schema(exclude=True)
class SendRemindersView(APIView):
    """Called once a day by a scheduler (GitHub Actions) with the X-Cron-Secret header."""

    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        expected = settings.CRON_SECRET
        given = request.headers.get("X-Cron-Secret", "")
        if not expected or not hmac.compare_digest(given.encode(), expected.encode()):
            return Response({"detail": "Not allowed."}, status=status.HTTP_403_FORBIDDEN)
        sent, failed = send_due_reminders()
        record(request, Action.REMINDERS_SENT, f"Sent {sent} appointment reminders ({failed} failed)")
        return Response({"sent": sent, "failed": failed})
