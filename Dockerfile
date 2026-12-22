# Use an official Python runtime as a parent image
FROM scratch AS wheels
FROM python:3.12-slim

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PORT=8080

# Set work directory
WORKDIR /app

# Runtime dependencies use binary wheels on Linux. Keep build tools out of the image.
# Install python dependencies
COPY requirements.txt /app/
COPY requirements-constraints.txt /app/
ARG OFFLINE=false
RUN --mount=type=bind,from=wheels,target=/wheels \
    --mount=type=cache,target=/root/.cache/pip \
    if [ "$OFFLINE" = true ]; then export PIP_NO_INDEX=1 PIP_FIND_LINKS=/wheels; fi && \
    python -m pip install --prefer-binary -c requirements-constraints.txt -r requirements.txt && \
    python -m pip check

# Copy project
COPY --chown=1000:1000 . /app/

# Create non-root user
RUN useradd -m -u 1000 appuser && \
    chown appuser:appuser /app

# Switch to non-root user
USER appuser

# Collect static files
# Need dummy secret key for collectstatic
RUN REDIS_URL=redis://localhost:6379/0 SECRET_KEY=dummy-key-for-build ALLOWED_HOSTS=127.0.0.1 \
    DB_ENGINE=django.db.backends.postgresql GS_BUCKET_NAME=build-public-media PRIVATE_MEDIA_BUCKET_NAME=build-private-media \
    python manage.py collectstatic --noinput

# Run migrations only when RUN_MIGRATIONS=true (set in Cloud Build or deploy job, not on every cold start)
# Use: docker run -e RUN_MIGRATIONS=true ... to run migrations; otherwise start app directly
COPY docker-entrypoint.sh /app/docker-entrypoint.sh
USER root
RUN sed -i 's/\r$//' /app/docker-entrypoint.sh && chmod +x /app/docker-entrypoint.sh
USER appuser

ENTRYPOINT ["/app/docker-entrypoint.sh"]
CMD ["sh", "-c", "exec gunicorn --bind :${PORT:-8080} --workers 2 --threads \"${WEB_THREADS:-4}\" --keep-alive 10 --timeout 60 config.wsgi:application"]
