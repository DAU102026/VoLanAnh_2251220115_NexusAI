import os
import sys
from django.apps import AppConfig


class CoreConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'core'

    def ready(self):
        # Chỉ khôi phục các job nền bị gián đoạn khi khởi động web server thực tế
        # (Bỏ qua khi chạy migrate, makemigrations, test, collectstatic, dumpdata, shell)
        cmd_args = ' '.join(sys.argv).lower()
        skip_cmds = ('makemigrations', 'migrate', 'collectstatic', 'test', 'dumpdata', 'loaddata', 'seed_demo_data', 'check')
        if any(k in cmd_args for k in skip_cmds):
            return
        # Với runserver có auto-reloader, chỉ chạy trong tiến trình con thực sự (RUN_MAIN=true) hoặc gunicorn
        is_gunicorn = 'gunicorn' in (sys.argv[0] if sys.argv else '').lower()
        is_runserver_main = ('runserver' in cmd_args) and (os.environ.get('RUN_MAIN') == 'true')
        if is_gunicorn or is_runserver_main:
            try:
                from django.contrib.auth.models import User
                from django.core.management import call_command
                if not User.objects.exists():
                    call_command('seed_demo_data')
            except Exception as ex:
                print(f"[CoreConfig] Auto-seed skipped/failed: {ex}", file=sys.stderr)
            try:
                from .tasks import reconcile_interrupted_jobs
                reconcile_interrupted_jobs()
            except Exception as ex:
                print(f"[CoreConfig] Reconcile skipped/failed: {ex}", file=sys.stderr)
