web: gunicorn backend.nexus_ai.wsgi:application --bind 0.0.0.0:$PORT --workers 2 --threads 4
worker: celery -A backend.nexus_ai worker --loglevel=info --concurrency=4
