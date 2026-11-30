# Load the Celery app in every process (web and worker) so that @shared_task
# binds to it and picks up the CELERY_* settings. Without this, web processes
# fall back to Celery's default app and broker (amqp://localhost), and every
# .delay() call fails with a connection error.
try:
    from .celery import app as celery_app
except ImportError:  # Celery not installed: core.utils.tasking runs tasks inline.
    celery_app = None

__all__ = ('celery_app',)
