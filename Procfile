web: gunicorn config.wsgi:application --bind :$PORT --workers 2 --threads "${WEB_THREADS:-4}" --keep-alive 10 --timeout 60 --log-file -
worker: celery -A config worker -l info --concurrency=2
