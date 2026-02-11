from django.apps import AppConfig


class CoreConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.core'


    def ready(self):
        # We import inside the method to avoid "Apps not ready" errors
        from . import scheduler
        import os

        # This check is crucial!
        # It prevents the scheduler from running twice if you use
        # the auto-reloader during development.
        if os.environ.get('RUN_MAIN') or os.environ.get('WERKZEUG_RUN_MAIN'):
            scheduler.start()