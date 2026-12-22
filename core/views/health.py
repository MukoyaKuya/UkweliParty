import logging
from uuid import uuid4

from django.core.cache import cache
from django.db import DatabaseError, connection
from django.http import HttpRequest, HttpResponse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_safe
from redis.exceptions import RedisError


@never_cache
@require_safe
def readiness(request: HttpRequest) -> HttpResponse:
    dependency = "database"
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
        dependency = "cache"
        token = uuid4().hex
        key = f"ready:{token}"
        cache.set(key, token, timeout=10)
        if cache.get(key) == token:
            return HttpResponse("ready", content_type="text/plain")
    except (DatabaseError, RedisError, OSError):
        pass
    logging.getLogger(__name__).warning("Readiness failed dependency=%s", dependency)
    return HttpResponse("unavailable", status=503, content_type="text/plain")
