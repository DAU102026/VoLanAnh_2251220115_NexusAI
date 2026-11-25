import os

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'nexus_ai.settings')

try:
    from celery import Celery
    app = Celery('nexus_ai')
    app.config_from_object('django.conf:settings', namespace='CELERY')
    app.autodiscover_tasks()

    @app.task(bind=True, ignore_result=True)
    def debug_task(self):
        print(f'Request: {self.request!r}')
except ImportError:
    app = None
