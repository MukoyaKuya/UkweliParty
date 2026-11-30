"""
Client IP resolution behind trusted reverse proxies.

Each proxy in front of Django *appends* the address it received the request
from to X-Forwarded-For. Anything to the left of those entries was supplied by
the client and can be forged, so the real client IP is the entry added by the
outermost trusted proxy: the Nth entry from the right, where N is
settings.TRUSTED_PROXY_COUNT.

    Cloud Run (Google Front End)          -> TRUSTED_PROXY_COUNT = 1 (default)
    nginx in docker-compose               -> 1
    External HTTPS LB in front of Run     -> 2
    No proxy (runserver)                  -> 0 (REMOTE_ADDR is used)
"""
import ipaddress

from django.conf import settings


def _valid_ip(value):
    try:
        return str(ipaddress.ip_address(value))
    except ValueError:
        return None


def get_client_ip(request):
    """Return the best non-spoofable client IP for the request."""
    remote_addr = request.META.get('REMOTE_ADDR') or ''
    trusted = getattr(settings, 'TRUSTED_PROXY_COUNT', 1)

    if trusted > 0:
        forwarded = request.META.get('HTTP_X_FORWARDED_FOR', '')
        hops = [h.strip() for h in forwarded.split(',') if h.strip()]
        if hops:
            # If fewer hops than proxies are present, the left-most is the best we have.
            candidate = hops[-trusted] if len(hops) >= trusted else hops[0]
            ip = _valid_ip(candidate)
            if ip:
                return ip

    return _valid_ip(remote_addr) or 'unknown'


def ratelimit_client_ip(group, request):
    """django-ratelimit key function: rate-limit per real client IP."""
    return get_client_ip(request)
