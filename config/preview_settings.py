"""Local tunnel settings. Start with scripts/tunnel.py, never use for deployment."""

import os
from urllib.parse import urlsplit

# Load local database/storage defaults, then disable debug before URL resolution.
os.environ["DEBUG"] = "True"
from .settings import *  # noqa: F403,E402

_origin = os.environ["PREVIEW_ORIGIN"].rstrip("/")
_url = urlsplit(_origin)
if _url.scheme != "https" or not _url.hostname or _url.path:
    raise ValueError("PREVIEW_ORIGIN must be an HTTPS origin")
DEBUG = False
ALLOWED_HOSTS = ["localhost", "127.0.0.1", _url.hostname]
CSRF_TRUSTED_ORIGINS = [_origin]
SITE_BASE_URL = _origin
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
ROOT_URLCONF = "config.preview_urls"
