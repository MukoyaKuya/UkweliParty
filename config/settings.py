import os
import sys
from pathlib import Path

from dotenv import load_dotenv

from .admin_ui import CKEDITOR_5_CONFIGS as CKEDITOR_5_CONFIGS
from .admin_ui import UNFOLD as UNFOLD
from .database import database_settings

# Load .env file
load_dotenv()

# Fix for JFIF images on Windows
import mimetypes
mimetypes.add_type("image/jpeg", ".jfif", True)

# Google Cloud Logging (Production Only) - deferred to avoid blocking cold start
def setup_cloud_logging():
    if os.environ.get('GOOGLE_CLOUD_PROJECT') and not os.environ.get('DEBUG', 'False') == 'True':
        try:
            import importlib
            cloud_logging = importlib.import_module('google.cloud.logging')
            client = cloud_logging.Client()
            client.setup_logging()
            print("✅ Google Cloud Logging configured")
        except Exception as e:
            print(f"⚠️ Google Cloud Logging setup failed: {e}")


def _defer_cloud_logging():
    """Run in background to avoid blocking cold start."""
    import threading
    def _run():
        setup_cloud_logging()
    t = threading.Thread(target=_run, daemon=True)
    t.start()


_defer_cloud_logging()




# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent


# Quick-start development settings - unsuitable for production
# See https://docs.djangoproject.com/en/5.0/howto/deployment/checklist/

# SECURITY WARNING: keep the secret key used in production secret!
# In production, SECRET_KEY must be set via environment variable
_secret_key = os.environ.get('SECRET_KEY')
if not _secret_key:
    if os.environ.get('DEBUG', 'False') == 'True':
        # Only allow insecure key in explicit debug mode
        _secret_key = 'django-insecure-dev-only-key-do-not-use-in-production'
    else:
        raise ValueError("SECRET_KEY environment variable must be set in production!")
SECRET_KEY = _secret_key

# SECURITY WARNING: don't run with debug turned on in production!
# Defaults to False for safety - must explicitly set DEBUG=True for development
DEBUG = os.environ.get('DEBUG', 'False') == 'True'

# ALLOWED_HOSTS must be configured properly
_allowed_hosts = os.environ.get('ALLOWED_HOSTS')
if not _allowed_hosts:
    if DEBUG:
        ALLOWED_HOSTS = ['127.0.0.1', 'localhost', '.localhost']
    else:
        raise ValueError("ALLOWED_HOSTS environment variable must be set in production!")
else:
    ALLOWED_HOSTS = _allowed_hosts.split(',')

# CSRF Trusted Origins
_csrf_origins = os.environ.get('CSRF_TRUSTED_ORIGINS')
if _csrf_origins:
    CSRF_TRUSTED_ORIGINS = _csrf_origins.split(',')
else:
    # Default fallback for development
    CSRF_TRUSTED_ORIGINS = [
        'http://127.0.0.1:8080',
        'http://localhost:8080',
    ]

# Site Base URL (Used for absolute links and embeds)
SITE_BASE_URL = os.environ.get('SITE_BASE_URL', 'http://127.0.0.1:8080' if DEBUG else 'https://ukweliparty.org')


# Application definition

INSTALLED_APPS = [
    'unfold',
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'whitenoise.runserver_nostatic', # Add whitenoise
    'django.contrib.staticfiles',
    
    # Third-party
    'csp',  # registers django-csp system checks (catches outdated CSP_* settings)
    'django_htmx',
    'django_ratelimit',
    'easy_thumbnails',
    'image_cropping',
    'django_ckeditor_5',
    'django_recaptcha',

    # Local
    'core',
    'users',
    'finance',
    'aspirants',
    'commerce',
    'rest_framework',
    'django_filters',
    'drf_spectacular',  # API documentation
]

REST_FRAMEWORK = {
    'DEFAULT_PAGINATION_CLASS': 'rest_framework.pagination.PageNumberPagination',
    'PAGE_SIZE': 10,
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework.authentication.SessionAuthentication',
    ],
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.IsAuthenticated',
    ],
    'DEFAULT_FILTER_BACKENDS': ['django_filters.rest_framework.DjangoFilterBackend'],
    'DEFAULT_THROTTLE_CLASSES': [
        'rest_framework.throttling.AnonRateThrottle',
        'rest_framework.throttling.UserRateThrottle',
    ],
    'DEFAULT_THROTTLE_RATES': {
        'anon': '100/hour',  # Anonymous users: 100 requests per hour
        'user': '1000/hour',  # Authenticated users: 1000 requests per hour
    },
    'DEFAULT_SCHEMA_CLASS': 'drf_spectacular.openapi.AutoSchema',
}

# DRF Spectacular Settings (API Documentation)
SPECTACULAR_SETTINGS = {
    'TITLE': 'Ukweli Party API',
    'DESCRIPTION': 'API documentation for the Ukweli Party of Kenya civic platform',
    'VERSION': '1.0.0',
    'SERVE_INCLUDE_SCHEMA': False,
    'SCHEMA_PATH_PREFIX': '/api/v[0-9]',
    'COMPONENT_SPLIT_REQUEST': True,
    'SORT_OPERATIONS': False,
}

# Image Cropping Settings
from easy_thumbnails.conf import Settings as thumbnail_settings
THUMBNAIL_PROCESSORS = (
    'image_cropping.thumbnail_processors.crop_corners',
) + thumbnail_settings.THUMBNAIL_PROCESSORS

SILENCED_SYSTEM_CHECKS = [
    'django_ratelimit.E003',
    'django_ratelimit.W001',
]

# Number of reverse proxies in front of Django that append to X-Forwarded-For.
# Used by core.utils.request.get_client_ip (rate limiting, request logging).
# Cloud Run / nginx = 1; external HTTPS load balancer + Cloud Run = 2; none = 0.
TRUSTED_PROXY_COUNT = int(os.environ.get('TRUSTED_PROXY_COUNT', '1'))

# Ratelimit Settings
RATELIMIT_USE_CACHE = 'default'
RATELIMIT_ENABLE = True

from .cache import cache_settings

TESTING = 'test' in sys.argv
REDIS_URL = os.environ.get('REDIS_URL', '').strip()
CACHES = cache_settings(REDIS_URL, debug=DEBUG, testing=TESTING)
# Keep rendered PDF pages separate from rate limits and shared Redis.
CACHES["pdf_pages"] = {
    "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
    "LOCATION": "pdf-pages",
    "TIMEOUT": 300,
    "OPTIONS": {"MAX_ENTRIES": 48},
}
# Keep registration ownership durable across cache outages and evictions.
SESSION_ENGINE = 'django.contrib.sessions.backends.db'

# Celery Configuration
CELERY_BROKER_URL = os.environ.get('CELERY_BROKER_URL') or REDIS_URL or 'redis://localhost:6379/0'
CELERY_RESULT_BACKEND = os.environ.get('CELERY_RESULT_BACKEND', CELERY_BROKER_URL)
if TESTING:
    CELERY_BROKER_URL = 'memory://'
    CELERY_RESULT_BACKEND = 'cache+memory://'
    CELERY_TASK_EAGER_PROPAGATES = True
CELERY_BROKER_CONNECTION_RETRY_ON_STARTUP = True
CELERY_WORKER_PREFETCH_MULTIPLIER = 1
CELERY_ACCEPT_CONTENT = ['json']
CELERY_TASK_SERIALIZER = 'json'
CELERY_RESULT_SERIALIZER = 'json'
CELERY_TIMEZONE = 'Africa/Nairobi'
CELERY_TASK_TRACK_STARTED = True
CELERY_TASK_TIME_LIMIT = 30 * 60  # 30 minutes
# Development and tests run inline. Production uses the configured worker unless
# the operator explicitly selects inline execution for a staged rollout.
CELERY_TASK_ALWAYS_EAGER = (
    TESTING
    or os.environ.get("CELERY_TASK_ALWAYS_EAGER", str(DEBUG)).lower() == "true"
)

# Proxy & Security Settings (Critical for Cloud Run + Nginx)
SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
USE_X_FORWARDED_HOST = True

if not DEBUG:
    # Force HTTPS
    SECURE_SSL_REDIRECT = True
    # HSTS Settings
    SECURE_HSTS_SECONDS = 31536000  # 1 year
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_HSTS_PRELOAD = True
    # Secure Cookies
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True

# Content Security Policy (CSP) Configuration
# django-csp >= 4.0 only reads CONTENT_SECURITY_POLICY; the old CSP_* settings are ignored.
# Every external host below is referenced by a template — add new hosts here when
# introducing a third-party script, embed, or API, or the browser will block it.
from csp.constants import NONE, SELF, UNSAFE_EVAL, UNSAFE_INLINE

_csp_script_src = [
    SELF, UNSAFE_INLINE,
    "https://unpkg.com",                      # htmx, leaflet
    "https://maps.googleapis.com",            # Places autocomplete (join forms)
    "https://maps.gstatic.com",
    "https://www.google.com",                 # reCAPTCHA
    "https://www.gstatic.com",
]
if DEBUG:
    _csp_script_src.append(UNSAFE_EVAL)

CONTENT_SECURITY_POLICY = {
    "DIRECTIVES": {
        "default-src": [SELF],
        "script-src": _csp_script_src,
        "style-src": [
            SELF, UNSAFE_INLINE,
            "https://fonts.googleapis.com",
            "https://unpkg.com",              # leaflet.css
            "https://cdnjs.cloudflare.com",   # cropper.css (aspirant registration)
        ],
        "font-src": [SELF, "data:", "https://fonts.gstatic.com"],
        "img-src": [
            SELF, "data:", "blob:",           # blob: for photo upload/crop previews
            "https://storage.googleapis.com",
            "https://flagcdn.com",
            "https://unpkg.com",              # leaflet marker icons
            "https://maps.googleapis.com",
            "https://maps.gstatic.com",
            "https://*.ggpht.com",
            "https://i.ytimg.com",
        ],
        "connect-src": [
            SELF,
            "https://fonts.googleapis.com",           # Google Fonts CSS
            "https://fonts.gstatic.com",              # Google Fonts woff2
            "https://kenyaareadata.vercel.app",       # county/constituency/ward lookups
            "https://nominatim.openstreetmap.org",    # reverse geocoding
            "https://maps.googleapis.com",
        ],
        "frame-src": [
            SELF, "https://storage.googleapis.com",
            "https://www.youtube.com",
            "https://www.youtube-nocookie.com",
            "https://player.vimeo.com",
            "https://www.google.com",         # reCAPTCHA widget
        ],
        "media-src": [SELF, "https://storage.googleapis.com"],
        "worker-src": [SELF],
        "object-src": [NONE],
        "frame-ancestors": [NONE],
        "base-uri": [SELF],
        "form-action": [SELF],
    },
}



MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.middleware.gzip.GZipMiddleware',  # Enable Gzip Compression
    'csp.middleware.CSPMiddleware',  # Content Security Policy
    'whitenoise.middleware.WhiteNoiseMiddleware', # Add whitenoise
    'django.contrib.sessions.middleware.SessionMiddleware',

    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'core.editorial_access.AdminRoleMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    
    'core.middleware.CacheStatsMiddleware',  # Cache performance monitoring
    'core.middleware.ErrorMonitoringMiddleware',  # MasterCheck Sentry-like error tracking
    'django_htmx.middleware.HtmxMiddleware',
]

ROOT_URLCONF = 'config.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'OPTIONS': {
            'builtins': ['core.templatetags.platform_copy'],
            'loaders': [
                ('core.site_copy_loader.Loader', [
                    'django.template.loaders.filesystem.Loader',
                    'django.template.loaders.app_directories.Loader',
                ]),
            ],
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'core.context_processors.site_settings',  # Make site settings available globally
            ],
        },
    },
]

WSGI_APPLICATION = 'config.wsgi.application'


DATABASES = {'default': database_settings(os.environ, BASE_DIR)}


# Password validation
# https://docs.djangoproject.com/en/5.0/ref/settings/#auth-password-validators

AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]


# Internationalization
# https://docs.djangoproject.com/en/5.0/topics/i18n/

LANGUAGE_CODE = 'en-us'

TIME_ZONE = 'Africa/Nairobi'

USE_I18N = False

USE_TZ = True





# Static files (CSS, JavaScript, Images)
# https://docs.djangoproject.com/en/5.0/howto/static-files/

STATIC_URL = 'static/'
STATICFILES_DIRS = [BASE_DIR / 'static']
STATIC_ROOT = BASE_DIR / 'staticfiles'

# Media files
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'
PRIVATE_MEDIA_ROOT = Path(os.environ.get("PRIVATE_MEDIA_ROOT") or BASE_DIR / "private_media")
PRIVATE_MEDIA_BUCKET_NAME = os.environ.get('PRIVATE_MEDIA_BUCKET_NAME', '')

# STORAGES Configuration (Django 4.2+)
STORAGES = {
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedStaticFilesStorage",
    },
    "default": {
        "BACKEND": "django.core.files.storage.FileSystemStorage",
    },
}

# Compatibility for libraries still using DEFAULT_FILE_STORAGE (e.g., django-ckeditor-5)
DEFAULT_FILE_STORAGE = "django.core.files.storage.FileSystemStorage"

# Use standard static storage in development/tests to avoid manifest errors
if DEBUG:
    STORAGES["staticfiles"]["BACKEND"] = "django.contrib.staticfiles.storage.StaticFilesStorage"

# WhiteNoise Configuration for Performance
WHITENOISE_COMPRESS_OFFLINE = True  # Pre-compress static files
WHITENOISE_COMPRESS_OFFLINE_MANIFEST = "staticfiles.json"
WHITENOISE_USE_FINDERS = DEBUG  # Only use finders in development
WHITENOISE_MAX_AGE = 300  # Unhashed paths may change between releases.
WHITENOISE_ALLOW_ALL_ORIGINS = False  # Security: only allow same-origin
WHITENOISE_SKIP_COMPRESS_EXTENSIONS = ('jpg', 'jpeg', 'png', 'gif', 'webp', 'zip', 'gz', 'tgz', 'bz2', 'tbz', 'xz', 'br', 'swf', 'flv', 'woff', 'woff2')
WHITENOISE_ADD_HEADERS_FUNCTION = None  # Use default headers


# Persistent Storage (Google Cloud Storage) for production
GS_BUCKET_NAME = os.environ.get('GS_BUCKET_NAME')
if not DEBUG and (not GS_BUCKET_NAME or not PRIVATE_MEDIA_BUCKET_NAME):
    raise ValueError('Production requires separate public and private media buckets')
if GS_BUCKET_NAME and PRIVATE_MEDIA_BUCKET_NAME == GS_BUCKET_NAME:
    raise ValueError('PRIVATE_MEDIA_BUCKET_NAME must differ from GS_BUCKET_NAME')
if not DEBUG and not TESTING and DATABASES["default"]["ENGINE"] != "django.db.backends.postgresql":
    raise ValueError("Production requires PostgreSQL")

if GS_BUCKET_NAME:
    STORAGES["default"]["BACKEND"] = "storages.backends.gcloud.GoogleCloudStorage"
    GS_DEFAULT_ACL = None  # Use bucket policy
    GS_QUERYSTRING_AUTH = False # Disable signed URLs (public bucket)
    # Ensure media is served through the bucket
    MEDIA_URL = f'https://storage.googleapis.com/{GS_BUCKET_NAME}/'

# Default primary key field type
# https://docs.djangoproject.com/en/5.0/ref/settings/#default-auto-field

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# The PDF viewer loads media directly. Application pages cannot be framed.
X_FRAME_OPTIONS = 'DENY'

# Email Configuration
EMAIL_BACKEND = os.environ.get('EMAIL_BACKEND', 'django.core.mail.backends.console.EmailBackend')
EMAIL_HOST = os.environ.get('EMAIL_HOST', 'smtp.gmail.com')
EMAIL_PORT = int(os.environ.get('EMAIL_PORT', 587))
EMAIL_USE_TLS = os.environ.get('EMAIL_USE_TLS', 'True') == 'True'
EMAIL_HOST_USER = os.environ.get('EMAIL_HOST_USER', '')
EMAIL_HOST_PASSWORD = os.environ.get('EMAIL_HOST_PASSWORD', '')
DEFAULT_FROM_EMAIL = os.environ.get('DEFAULT_FROM_EMAIL', 'Ukweli Party <info@ukweliparty.org>')
CONTACT_EMAIL = os.environ.get('CONTACT_EMAIL', 'info@ukweliparty.org')

# Location APIs
GOOGLE_MAPS_API_KEY = os.environ.get('GOOGLE_MAPS_API_KEY', '')

# reCAPTCHA (optional - set RECAPTCHA_PUBLIC_KEY and RECAPTCHA_PRIVATE_KEY for join/coordinator forms)
RECAPTCHA_PUBLIC_KEY = os.environ.get('RECAPTCHA_PUBLIC_KEY', '')
RECAPTCHA_PRIVATE_KEY = os.environ.get('RECAPTCHA_PRIVATE_KEY', '')
RECAPTCHA_TESTING = os.environ.get('RECAPTCHA_TESTING', 'False') == 'True'

# M-PESA callback protection. Set a long random token in production.
MPESA_CALLBACK_TOKEN = os.environ.get('MPESA_CALLBACK_TOKEN', '')

# Error monitoring
SENTRY_DSN = os.environ.get('SENTRY_DSN', '')
if SENTRY_DSN:
    import sentry_sdk
    sentry_sdk.init(
        dsn=SENTRY_DSN,
        send_default_pii=False,
        traces_sample_rate=float(os.environ.get('SENTRY_TRACES_SAMPLE_RATE', '0')),
    )
