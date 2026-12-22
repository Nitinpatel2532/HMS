from django.core.management.base import BaseCommand
from django.utils import timezone

from demo.models import DemoState
from demo.seed import build_demo_data


class Command(BaseCommand):
    help = "Rebuild the live-demo data now (demo accounts, doctors, patients, visits, bills, reports)."

    def handle(self, *args, **options):
        counts = build_demo_data()
        DemoState.objects.update_or_create(pk=1, defaults={"seeded_at": timezone.now()})
        self.stdout.write(self.style.SUCCESS("Demo data rebuilt: " + ", ".join(f"{v} {k}" for k, v in counts.items())))
