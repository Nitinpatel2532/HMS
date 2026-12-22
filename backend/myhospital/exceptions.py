from rest_framework.exceptions import Throttled
from rest_framework.views import exception_handler


def api_exception_handler(exc, context):
    """DRF's handler, with a plainer message when a rate limit is hit."""
    if isinstance(exc, Throttled):
        wait = int(exc.wait or 0)
        if wait >= 120:
            when = f"{round(wait / 60)} minutes"
        elif wait > 1:
            when = f"{wait} seconds"
        else:
            when = "a moment"
        exc.detail = f"Too many attempts. Please wait {when} and try again."
    return exception_handler(exc, context)
