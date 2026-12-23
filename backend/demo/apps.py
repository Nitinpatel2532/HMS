from django.apps import AppConfig


class DemoConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "demo"
    verbose_name = "Live demo"

    def ready(self):
        from myhospital import schema  # noqa: F401  registers the JWT scheme for /api/docs/
