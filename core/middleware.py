"""
Cache monitoring middleware for tracking performance metrics.
"""

import time
import logging
from redis.exceptions import RedisError
from django.http import HttpResponse
from django.utils.cache import add_never_cache_headers
from django.core.cache import cache
from django.utils.deprecation import MiddlewareMixin


class CacheStatsMiddleware(MiddlewareMixin):
    """
    Middleware to add cache statistics and processing time headers.
    """
    
    def process_request(self, request):
        """Record request start time."""
        request._cache_start_time = time.perf_counter()
        return None
    
    def process_response(self, request, response):
        """Add performance headers to response."""
        if hasattr(request, '_cache_start_time'):
            duration = time.perf_counter() - request._cache_start_time
            response['X-Processing-Time'] = f'{duration:.3f}s'
        
        # Add cache stats for admin users
        if request.path.startswith('/admin/') and response.status_code < 500 and request.user.is_staff:
            from core.cache_utils import get_cache_stats
            try:
                stats = cache.get_or_set('monitoring:redis-stats', get_cache_stats, 60)
            except RedisError:
                return response
            if stats:
                response['X-Cache-Hit-Rate'] = stats.get('hit_rate', 'N/A')
        
        return response


class ErrorMonitoringMiddleware(MiddlewareMixin):
    """
    MasterCheck middleware — captures unhandled exceptions automatically
    (skipping expected 404/PermissionDenied noise) without ever breaking requests.
    """

    def process_exception(self, request, exception):
        if isinstance(exception, RedisError):
            logging.getLogger(__name__).warning("Redis unavailable during %s", request.method)
            response = HttpResponse("unavailable", status=503, content_type="text/plain")
            add_never_cache_headers(response)
            if request.method in ("GET", "HEAD"):
                response["Retry-After"] = "5"
            return response

        from django.core.exceptions import PermissionDenied
        from django.http import Http404

        if isinstance(exception, (Http404, PermissionDenied)):
            return None

        from core.monitoring import capture_exception
        capture_exception(exception, request=request, level="error", status_code=500)
        return None
