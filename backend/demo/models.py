from django.db import models


class DemoState(models.Model):
    """A single row recording when the demo data was last rebuilt."""

    seeded_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"Demo data built {self.seeded_at or 'never'}"
