from django.db import models
from django.db.models.functions import Lower


class Department(models.Model):
    name = models.CharField(max_length=80, unique=True)
    description = models.CharField(max_length=255, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        # Case-insensitive A-Z, the same on PostgreSQL and SQLite.
        ordering = [Lower("name")]

    def __str__(self):
        return self.name
