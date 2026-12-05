from django.core.management.base import BaseCommand

from apps.audit.services import process_pending


class Command(BaseCommand):
    help = "Memproses peristiwa outbox yang tertunda (peran Background Worker)."

    def handle(self, *args, **options):
        n = process_pending()
        self.stdout.write(self.style.SUCCESS(f"{n} peristiwa diproses."))
