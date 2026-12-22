from typing import Any

from redis.backoff import NoBackoff
from redis.retry import Retry


def cache_settings(redis_url: str, *, debug: bool, testing: bool) -> dict[str, Any]:
    if testing or (debug and not redis_url):
        return {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}}
    if not redis_url:
        raise ValueError("REDIS_URL must be set in production for rate limiting")
    return {
        "default": {
            "BACKEND": "django_redis.cache.RedisCache",
            "LOCATION": redis_url,
            "OPTIONS": {
                "CLIENT_CLASS": "django_redis.client.DefaultClient",
                "CONNECTION_POOL_KWARGS": {
                    "max_connections": 50,
                    # Avoid tying up HTTP threads or replaying throttle increments.
                    "retry": Retry(NoBackoff(), 0),
                },
                "SOCKET_CONNECT_TIMEOUT": 1,
                "SOCKET_TIMEOUT": 1,
                "COMPRESSOR": "django_redis.compressors.zlib.ZlibCompressor",
                "IGNORE_EXCEPTIONS": False,  # Rate limits must fail closed.
            },
            "KEY_PREFIX": "ukweli_party",
            "VERSION": 2,
            "TIMEOUT": 300,  # Default 5 minutes
        }
    }
