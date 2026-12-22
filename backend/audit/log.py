import logging

from .models import AuditLog

logger = logging.getLogger(__name__)

Action = AuditLog.Action


def client_ip(request):
    if request is None:
        return None
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR", "")
    ip = forwarded.split(",")[0].strip() if forwarded else request.META.get("REMOTE_ADDR")
    return ip or None


def record(request, action, summary, target=None, actor=None, actor_email=""):
    """Write one activity-log line. Never raises: logging must not break the action."""
    try:
        user = actor
        if user is None and request is not None and getattr(request, "user", None):
            user = request.user if request.user.is_authenticated else None
        AuditLog.objects.create(
            actor=user,
            actor_email=(user.email if user else actor_email)[:254],
            actor_role=user.role if user else "",
            action=action,
            target_type=target._meta.model_name if target is not None else "",
            target_id=str(target.pk) if target is not None else "",
            summary=summary[:255],
            ip_address=client_ip(request),
        )
    except Exception:  # noqa: BLE001
        logger.exception("Could not write audit log entry")
