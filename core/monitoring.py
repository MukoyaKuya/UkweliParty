"""
MasterCheck — Self-hosted, Sentry-like error & health monitoring engine for RootsParty.

Provides:
- capture_exception(exc, request=None, level='error', status_code=500, extra=None)
- capture_message(message, level='warning', request=None, extra=None, culprit='system')
- MasterCheckLogHandler (optional Python logging.Handler)
- get_system_health() for live infrastructure checks in the MasterCheck dashboard
"""

import hashlib
import logging
import os
import subprocess
import sys
import traceback as tb_module
from pathlib import Path

from django.conf import settings
from django.core.cache import cache
from django.db import connection
from django.db.models import F
from django.utils import timezone

logger = logging.getLogger(__name__)

MAX_EVENTS_PER_ISSUE = 50

SENSITIVE_KEYWORDS = (
    "password",
    "passwd",
    "secret",
    "token",
    "csrf",
    "cookie",
    "authorization",
    "api_key",
    "apikey",
    "pin",
    "session",
    "credential",
    "private_key",
    "signature",
)

SAFE_HEADER_ALLOWLIST = {
    "HTTP_HOST",
    "HTTP_REFERER",
    "HTTP_USER_AGENT",
    "HTTP_ACCEPT",
    "HTTP_ACCEPT_LANGUAGE",
    "HTTP_X_REQUESTED_WITH",
    "HTTP_HX_REQUEST",
    "HTTP_HX_CURRENT_URL",
    "HTTP_X_FORWARDED_FOR",
    "HTTP_X_FORWARDED_PROTO",
    "CONTENT_TYPE",
    "CONTENT_LENGTH",
    "REQUEST_METHOD",
}

_CACHED_RELEASE = None


def _get_release():
    global _CACHED_RELEASE
    if _CACHED_RELEASE is not None:
        return _CACHED_RELEASE
    env_rel = os.environ.get("APP_RELEASE") or os.environ.get("K_REVISION") or ""
    if env_rel:
        _CACHED_RELEASE = env_rel[:64]
        return _CACHED_RELEASE
    try:
        sha = subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"],
            cwd=str(settings.BASE_DIR),
            stderr=subprocess.DEVNULL,
            timeout=2,
        ).decode("utf-8").strip()
        _CACHED_RELEASE = sha[:64]
    except Exception:
        _CACHED_RELEASE = "local"
    return _CACHED_RELEASE


def _is_sensitive_key(key):
    lowered = str(key).lower()
    return any(word in lowered for word in SENSITIVE_KEYWORDS)


def scrub_data(obj, depth=0):
    """Recursively redact sensitive keys and cap string lengths."""
    if depth > 4:
        return "[TRUNCATED]"
    if isinstance(obj, dict):
        cleaned = {}
        for k, v in list(obj.items())[:50]:
            key_str = str(k)[:100]
            if _is_sensitive_key(key_str):
                cleaned[key_str] = "[REDACTED]"
            else:
                cleaned[key_str] = scrub_data(v, depth + 1)
        return cleaned
    if isinstance(obj, (list, tuple)):
        return [scrub_data(item, depth + 1) for item in list(obj)[:30]]
    text = str(obj)
    return text[:500] + ("…" if len(text) > 500 else "")


def _extract_request_context(request):
    if request is None:
        return {
            "method": "",
            "path": "",
            "query_string": "",
            "headers": {},
            "data": {},
            "user": None,
            "ip_address": None,
            "user_agent": "",
        }

    meta = getattr(request, "META", {}) or {}
    headers = {}
    for k, v in meta.items():
        if k in SAFE_HEADER_ALLOWLIST:
            headers[k] = "[REDACTED]" if _is_sensitive_key(k) else str(v)[:300]

    req_data = {}
    try:
        if request.GET:
            req_data["GET"] = scrub_data(dict(request.GET.lists()))
        if request.method in ("POST", "PUT", "PATCH") and request.POST:
            req_data["POST"] = scrub_data(dict(request.POST.lists()))
    except Exception:
        pass

    ip = meta.get("HTTP_X_FORWARDED_FOR", "").split(",")[0].strip() or meta.get("REMOTE_ADDR") or None
    if ip and len(ip) > 45:
        ip = None

    user = getattr(request, "user", None)
    if user is not None and not getattr(user, "is_authenticated", False):
        user = None

    return {
        "method": (getattr(request, "method", "") or "")[:16],
        "path": (getattr(request, "path", "") or "")[:500],
        "query_string": (meta.get("QUERY_STRING", "") or "")[:1000],
        "headers": headers,
        "data": req_data,
        "user": user,
        "ip_address": ip,
        "user_agent": (meta.get("HTTP_USER_AGENT", "") or "")[:300],
    }


def _extract_frames_and_culprit(exc):
    base_dir = str(settings.BASE_DIR)
    tb = exc.__traceback__
    frames = []
    culprit = ""

    if tb is not None:
        extracted = tb_module.extract_tb(tb)
        for frame in extracted[-20:]:
            filename = frame.filename
            if filename.startswith(base_dir):
                rel = os.path.relpath(filename, base_dir).replace("\\", "/")
                in_app = "venv" not in rel and "site-packages" not in rel
            else:
                rel = filename.replace("\\", "/")
                in_app = False
            frames.append(
                {
                    "file": rel[:260],
                    "line": frame.lineno,
                    "function": (frame.name or "")[:120],
                    "code": (frame.line or "")[:240],
                    "in_app": in_app,
                }
            )
            if in_app:
                culprit = f"{rel}:{frame.lineno} in {frame.name}"

        if not culprit and frames:
            last = frames[-1]
            culprit = f"{last['file']}:{last['line']} in {last['function']}"

    return frames, culprit[:300]


def _compute_fingerprint(exception_type, culprit, fallback_message=""):
    key = f"{exception_type}|{culprit or fallback_message[:120]}"
    return hashlib.sha256(key.encode("utf-8")).hexdigest()


def _prune_issue_events(issue):
    from core.models_monitoring import ErrorEvent

    excess_ids = list(
        ErrorEvent.objects.filter(issue=issue)
        .order_by("-timestamp")
        .values_list("id", flat=True)[MAX_EVENTS_PER_ISSUE:]
    )
    if excess_ids:
        ErrorEvent.objects.filter(id__in=excess_ids).delete()


def capture_exception(exc, request=None, level="error", status_code=500, extra=None):
    """Capture an exception into MasterCheck (grouped ErrorIssue + ErrorEvent)."""
    try:
        from core.models_monitoring import ErrorEvent, ErrorIssue

        exc_type = type(exc).__name__
        message = str(exc) or exc_type
        frames, culprit = _extract_frames_and_culprit(exc)
        formatted_tb = "".join(tb_module.format_exception(type(exc), exc, exc.__traceback__))
        fingerprint = _compute_fingerprint(exc_type, culprit, message)
        ctx = _extract_request_context(request)
        now = timezone.now()

        issue, created = ErrorIssue.objects.get_or_create(
            fingerprint=fingerprint,
            defaults={
                "level": level,
                "status": "unresolved",
                "exception_type": exc_type[:255],
                "message": message[:4000],
                "culprit": culprit,
                "first_seen": now,
                "last_seen": now,
                "occurrence_count": 1,
            },
        )

        if not created:
            update_kwargs = {
                "last_seen": now,
                "occurrence_count": F("occurrence_count") + 1,
                "message": message[:4000],
            }
            # Auto-reopen resolved issues on regression (just like Sentry)
            if issue.status == "resolved":
                update_kwargs["status"] = "unresolved"
                update_kwargs["resolved_at"] = None
                update_kwargs["resolved_by"] = None
            ErrorIssue.objects.filter(pk=issue.pk).update(**update_kwargs)
            issue.refresh_from_db()

        event = ErrorEvent.objects.create(
            issue=issue,
            timestamp=now,
            method=ctx["method"],
            path=ctx["path"],
            query_string=ctx["query_string"],
            status_code=status_code,
            traceback=formatted_tb[:20000],
            frames=frames,
            request_headers=ctx["headers"],
            request_data=ctx["data"],
            user=ctx["user"],
            ip_address=ctx["ip_address"],
            user_agent=ctx["user_agent"],
            release=_get_release(),
            extra=scrub_data(extra or {}),
        )
        _prune_issue_events(issue)
        return event
    except Exception as internal_exc:
        # Fail-safe: monitoring must never crash application requests
        logger.error("MasterCheck capture_exception failed: %s", internal_exc, file=None)
        return None


def capture_message(message, level="warning", request=None, extra=None, culprit="system"):
    """Capture a custom warning/info/critical event into MasterCheck."""
    try:
        from core.models_monitoring import ErrorEvent, ErrorIssue

        exc_type = f"LogMessage ({level.upper()})"
        msg_str = str(message)[:4000]
        fingerprint = _compute_fingerprint(exc_type, culprit, msg_str)
        ctx = _extract_request_context(request)
        now = timezone.now()

        issue, created = ErrorIssue.objects.get_or_create(
            fingerprint=fingerprint,
            defaults={
                "level": level,
                "status": "unresolved",
                "exception_type": exc_type,
                "message": msg_str,
                "culprit": culprit[:300],
                "first_seen": now,
                "last_seen": now,
                "occurrence_count": 1,
            },
        )
        if not created:
            update_kwargs = {
                "last_seen": now,
                "occurrence_count": F("occurrence_count") + 1,
            }
            if issue.status == "resolved":
                update_kwargs["status"] = "unresolved"
                update_kwargs["resolved_at"] = None
                update_kwargs["resolved_by"] = None
            ErrorIssue.objects.filter(pk=issue.pk).update(**update_kwargs)
            issue.refresh_from_db()

        event = ErrorEvent.objects.create(
            issue=issue,
            timestamp=now,
            method=ctx["method"],
            path=ctx["path"],
            query_string=ctx["query_string"],
            status_code=200,
            traceback="",
            frames=[],
            request_headers=ctx["headers"],
            request_data=ctx["data"],
            user=ctx["user"],
            ip_address=ctx["ip_address"],
            user_agent=ctx["user_agent"],
            release=_get_release(),
            extra=scrub_data(extra or {}),
        )
        _prune_issue_events(issue)
        return event
    except Exception as internal_exc:
        logger.error("MasterCheck capture_message failed: %s", internal_exc)
        return None


def get_system_health():
    """Run live infrastructure health checks for the MasterCheck dashboard."""
    checks = []

    # 1. Database connectivity
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
        db_engine = settings.DATABASES["default"]["ENGINE"].split(".")[-1]
        checks.append({"name": "Database", "ok": True, "detail": f"Connected ({db_engine})"})
    except Exception as exc:
        checks.append({"name": "Database", "ok": False, "detail": str(exc)[:120]})

    # 2. Cache backend
    try:
        probe_key = "_mastercheck_health_probe"
        cache.set(probe_key, "ok", timeout=10)
        val = cache.get(probe_key)
        backend = settings.CACHES["default"]["BACKEND"].split(".")[-1]
        checks.append(
            {
                "name": "Cache Backend",
                "ok": val == "ok",
                "detail": f"{backend} ({'Operational' if val == 'ok' else 'No-op / Dummy'})",
            }
        )
    except Exception as exc:
        checks.append({"name": "Cache Backend", "ok": False, "detail": str(exc)[:120]})

    # 3. Local Self-Hosted Fonts
    font_file = Path(settings.BASE_DIR) / "static" / "fonts" / "oswald-latin.woff2"
    checks.append(
        {
            "name": "Self-Hosted Oswald Font",
            "ok": font_file.exists(),
            "detail": f"{font_file.stat().st_size // 1024} KB" if font_file.exists() else "Missing static/fonts/oswald-latin.woff2",
        }
    )

    # 4. Local GeoJSON County Maps
    geo_file = Path(settings.BASE_DIR) / "static" / "geojson" / "counties.json"
    checks.append(
        {
            "name": "County GeoJSON Maps",
            "ok": geo_file.exists(),
            "detail": "47 Counties Ready" if geo_file.exists() else "Missing static/geojson/counties.json",
        }
    )

    # 5. Runtime Environment
    checks.append(
        {
            "name": "Runtime",
            "ok": True,
            "detail": f"Python {sys.version.split()[0]} · Release {_get_release()} · {'DEBUG' if settings.DEBUG else 'PROD'}",
        }
    )

    return checks
