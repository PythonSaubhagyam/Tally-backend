from django.core.management.base import BaseCommand
from django_celery_beat.models import PeriodicTask, IntervalSchedule

class Command(BaseCommand):
    help = 'Setup Celery Beat periodic task for near-real-time Tally synchronization'

    def handle(self, *args, **options):
        # Create schedule: Every 1 minute (or 30 seconds)
        schedule, _ = IntervalSchedule.objects.get_or_create(
            every=1,
            period=IntervalSchedule.MINUTES,
        )

        task, created = PeriodicTask.objects.get_or_create(
            interval=schedule,
            name='Tally Near-Real-Time Sync (Every 1 min)',
            task='tally_sync.tasks.run_tally_sync_task',
        )
        if created:
            self.stdout.write(self.style.SUCCESS("Successfully created Celery Beat periodic task!"))
        else:
            self.stdout.write(self.style.SUCCESS("Celery Beat periodic task already exists."))
