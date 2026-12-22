"""Rate limits for the sign-in endpoints.

Each sensitive endpoint is limited twice: per client IP and per email address.
The email limit cannot be dodged by changing IPs or forging proxy headers.
Rates live in settings.REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"].
"""

from rest_framework.throttling import ScopedRateThrottle, SimpleRateThrottle


class IPRateThrottle(ScopedRateThrottle):
    """Per-IP limit for the view's `throttle_scope`."""


class EmailRateThrottle(SimpleRateThrottle):
    """Per-email limit, using the rate `<throttle_scope>_email`."""

    def allow_request(self, request, view):
        scope = getattr(view, "throttle_scope", None)
        if not scope:
            return True
        self.scope = f"{scope}_email"
        self.rate = self.get_rate()
        self.num_requests, self.duration = self.parse_rate(self.rate)
        return super().allow_request(request, view)

    def get_rate(self):
        if not getattr(self, "scope", None):
            return None
        return self.THROTTLE_RATES.get(self.scope)

    def get_cache_key(self, request, view):
        email = request.data.get("email") if hasattr(request.data, "get") else None
        if not email or not isinstance(email, str):
            return None
        return self.cache_format % {"scope": self.scope, "ident": email.strip().lower()}
