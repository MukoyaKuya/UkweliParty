#!/bin/sh
set -e

# Run migrations only when RUN_MIGRATIONS=true (run in Cloud Build / deploy job, not on every cold start)
if [ "$RUN_MIGRATIONS" = "true" ] || [ "$RUN_MIGRATIONS" = "True" ]; then
    echo "Running database migrations..."
    python manage.py migrate --noinput
fi

# Execute the main command (gunicorn)
exec "$@"
