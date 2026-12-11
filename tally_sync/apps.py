import os
import threading
import time
import logging
from django.apps import AppConfig

logger = logging.getLogger(__name__)

class TallySyncConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'tally_sync'

    def ready(self):
        import tally_sync.signals  # noqa

        # Run background auto-sync thread inside Django process
        if os.environ.get('RUN_MAIN') == 'true':
            def auto_sync_loop():
                time.sleep(3)  # Short pause on server startup
                from tally_sync.tasks import sync_tally_data
                logger.info("Background Tally auto-sync thread started.")
                while True:
                    try:
                        sync_tally_data(full_sync=False)
                    except Exception as e:
                        logger.error(f"Auto-sync loop exception: {e}")
                    time.sleep(10)  # Sync every 10 seconds

            thread = threading.Thread(target=auto_sync_loop, daemon=True)
            thread.start()

