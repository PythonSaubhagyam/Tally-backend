from django.core.management.base import BaseCommand
from tally_sync.tasks import sync_tally_data

class Command(BaseCommand):
    help = 'Sync data from TallyPrime to PostgreSQL database'

    def add_arguments(self, parser):
        parser.add_argument(
            '--full',
            action='store_true',
            help='Run full sync instead of incremental sync',
        )

    def handle(self, *args, **options):
        full_sync = options['full']
        self.stdout.write(self.style.NOTICE(f"Starting Tally sync (Full={full_sync})..."))
        try:
            result = sync_tally_data(full_sync=full_sync)
            self.stdout.write(self.style.SUCCESS(f"Sync complete: {result}"))
        except Exception as e:
            self.stdout.write(self.style.ERROR(f"Sync failed: {e}"))
