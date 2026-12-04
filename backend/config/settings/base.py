"""
Detex — Base Django Settings.

Common settings shared across all environments (development, production, testing).
"""

import logging
import os
import ssl
from datetime import timedelta
from pathlib import Path

import environ
from django.core.exceptions import ImproperlyConfigured

from config.redis_urls import redis_url_for_database

BASE_DIR = Path(__file__).resolve().parent.parent.parent
env = environ.Env()
environ.Env.read_env(os.path.join(BASE_DIR.parent, '.env'))

SECRET_KEY = env('DJANGO_SECRET_KEY', default='')
if not SECRET_KEY or len(SECRET_KEY) < 50:
    raise ImproperlyConfigured(
        'DJANGO_SECRET_KEY must be set and at least 50 characters long. '
        'Generate one with: python -c "from django.core.utils.crypto import get_random_string; print(get_random_string(64))"'
    )

DEBUG = env.bool('DEBUG', default=False)
ALLOWED_HOSTS = env.list('ALLOWED_HOSTS', default=['*'])

# ══════════════════════════════════════════
# INSTALLED APPS
# ══════════════════════════════════════════
INSTALLED_APPS = [
    # Django
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'django.contrib.postgres',

    # Third-party
    'rest_framework',
    'rest_framework_simplejwt',
    'rest_framework_simplejwt.token_blacklist',
    'corsheaders',
    'django_filters',
    'django_celery_beat',
    'django_celery_results',
    'storages',
    'drf_spectacular',
    'import_export',
    'channels',
    'django_prometheus',

    # Detex apps
    'apps.accounts',
    'apps.detection',
    'apps.humanizer',
    'apps.media_analysis',
    'apps.plagiarism',
    'apps.optimizer',
    'apps.billing',
    'apps.api_keys',
    'apps.reports',
    'apps.notifications',
    'apps.analytics',
]

AUTH_USER_MODEL = 'accounts.User'

# ══════════════════════════════════════════
# MIDDLEWARE
# ══════════════════════════════════════════
MIDDLEWARE = [
    'django_prometheus.middleware.PrometheusBeforeMiddleware',
    'corsheaders.middleware.CorsMiddleware',
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.locale.LocaleMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    'core.middleware.request_logging.RequestLoggingMiddleware',
    'core.middleware.maintenance.MaintenanceModeMiddleware',
    'django_prometheus.middleware.PrometheusAfterMiddleware',
]

ROOT_URLCONF = 'config.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [
            BASE_DIR / 'apps' / 'reports' / 'templates',
        ],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'config.wsgi.application'

# ══════════════════════════════════════════
# REST FRAMEWORK
# ══════════════════════════════════════════
REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework_simplejwt.authentication.JWTAuthentication',
    ],
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.IsAuthenticated',
    ],
    'DEFAULT_PAGINATION_CLASS': 'core.pagination.DetexPagination',
    'PAGE_SIZE': 20,
    'DEFAULT_THROTTLE_CLASSES': [
        'rest_framework.throttling.AnonRateThrottle',
        'rest_framework.throttling.UserRateThrottle',
    ],
    'DEFAULT_THROTTLE_RATES': {
        'anon': '30/minute',
        'user': '120/minute',
        'scan': '30/minute',
        'humanize': '10/minute',
    },
    'DEFAULT_SCHEMA_CLASS': 'drf_spectacular.openapi.AutoSchema',
    'DEFAULT_FILTER_BACKENDS': [
        'django_filters.rest_framework.DjangoFilterBackend',
        'rest_framework.filters.SearchFilter',
        'rest_framework.filters.OrderingFilter',
    ],
    'EXCEPTION_HANDLER': 'core.exceptions.detex_exception_handler',
    'DEFAULT_RENDERER_CLASSES': [
        'rest_framework.renderers.JSONRenderer',
    ],
}

# ══════════════════════════════════════════
# JWT
# ══════════════════════════════════════════
SIMPLE_JWT = {
    'ACCESS_TOKEN_LIFETIME': timedelta(minutes=15),
    'REFRESH_TOKEN_LIFETIME': timedelta(days=7),
    'ROTATE_REFRESH_TOKENS': True,
    'BLACKLIST_AFTER_ROTATION': True,
    'AUTH_HEADER_TYPES': ('Bearer',),
    'AUTH_TOKEN_CLASSES': ('rest_framework_simplejwt.tokens.AccessToken',),
    'TOKEN_OBTAIN_SERIALIZER': 'apps.accounts.serializers.DetexTokenObtainPairSerializer',
}

# ══════════════════════════════════════════
# DATABASE
# ══════════════════════════════════════════
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': env('DB_NAME', default='detex'),
        'USER': env('DB_USER', default='detex'),
        'PASSWORD': env('DB_PASSWORD', default=''),
        'HOST': env('DB_HOST', default='localhost'),
        'PORT': env('DB_PORT', default='5432'),
        'CONN_MAX_AGE': 600,
        'CONN_HEALTH_CHECKS': True,
        'OPTIONS': {
            'connect_timeout': 10,
        },
    }
}

# ══════════════════════════════════════════
# CACHE (Redis)
# ══════════════════════════════════════════
REDIS_URL = env('REDIS_URL', default='redis://localhost:6379')
REDIS_SUPPORTS_DB_INDEXES = env.bool('REDIS_SUPPORTS_DB_INDEXES', default=True)

CACHES = {
    'default': {
        'BACKEND': 'django.core.cache.backends.redis.RedisCache',
        'LOCATION': redis_url_for_database(REDIS_URL, 1, REDIS_SUPPORTS_DB_INDEXES),
        'TIMEOUT': 900,
        'KEY_PREFIX': 'detex:cache:default',
    },
    'rate_limit': {
        'BACKEND': 'django.core.cache.backends.redis.RedisCache',
        'LOCATION': redis_url_for_database(REDIS_URL, 3, REDIS_SUPPORTS_DB_INDEXES),
        'TIMEOUT': 60,
        'KEY_PREFIX': 'detex:cache:rate-limit',
    },
    'sessions': {
        'BACKEND': 'django.core.cache.backends.redis.RedisCache',
        'LOCATION': redis_url_for_database(REDIS_URL, 2, REDIS_SUPPORTS_DB_INDEXES),
        'TIMEOUT': 86400,
        'KEY_PREFIX': 'detex:cache:sessions',
    },
}

SESSION_ENGINE = 'django.contrib.sessions.backends.cache'
SESSION_CACHE_ALIAS = 'sessions'

# ══════════════════════════════════════════
# CELERY
# ══════════════════════════════════════════
CELERY_BROKER_URL = redis_url_for_database(REDIS_URL, 0, REDIS_SUPPORTS_DB_INDEXES)
CELERY_BROKER_CONNECTION_RETRY_ON_STARTUP = True
if REDIS_URL.startswith('rediss://'):
    CELERY_BROKER_USE_SSL = {'ssl_cert_reqs': ssl.CERT_REQUIRED}
CELERY_BROKER_TRANSPORT_OPTIONS = (
    {} if REDIS_SUPPORTS_DB_INDEXES else {'global_keyprefix': 'detex:celery:'}
)
CELERY_RESULT_BACKEND = 'django-db'
CELERY_BEAT_SCHEDULER = 'django_celery_beat.schedulers:DatabaseScheduler'
CELERY_TASK_TRACK_STARTED = True
CELERY_TASK_TIME_LIMIT = 300
CELERY_TASK_SOFT_TIME_LIMIT = 240
CELERY_WORKER_CONCURRENCY = env.int('CELERY_WORKERS', default=4)
CELERY_WORKER_PREFETCH_MULTIPLIER = 1
CELERY_TASK_ROUTES = {
    'apps.detection.tasks.*': {'queue': 'ml'},
    'apps.humanizer.tasks.*': {'queue': 'ml'},
    'apps.media_analysis.tasks.*': {'queue': 'media'},
    'apps.billing.tasks.*': {'queue': 'default'},
    'apps.notifications.tasks.*': {'queue': 'default'},
    'apps.reports.tasks.*': {'queue': 'default'},
    'apps.analytics.tasks.*': {'queue': 'default'},
}
CELERY_TASK_QUEUES = {
    'default': {'exchange': 'default', 'routing_key': 'default'},
    'ml': {'exchange': 'ml', 'routing_key': 'ml'},
    'media': {'exchange': 'media', 'routing_key': 'media'},
}

# ══════════════════════════════════════════
# CHANNELS (WebSocket)
# ══════════════════════════════════════════
ASGI_APPLICATION = 'config.asgi.application'
CHANNEL_LAYERS = {
    'default': {
        'BACKEND': 'channels_redis.core.RedisChannelLayer',
        'CONFIG': {
            'hosts': [REDIS_URL],
            'prefix': 'detex:channels',
        },
    },
}

# ══════════════════════════════════════════
# FILE STORAGE (MinIO/S3)
# ══════════════════════════════════════════
DEFAULT_FILE_STORAGE = 'storages.backends.s3boto3.S3Boto3Storage'
AWS_ACCESS_KEY_ID = env('MINIO_ACCESS_KEY', default='')
AWS_SECRET_ACCESS_KEY = env('MINIO_SECRET_KEY', default='')
AWS_STORAGE_BUCKET_NAME = env('S3_BUCKET', default='detex')
AWS_S3_ENDPOINT_URL = env('S3_ENDPOINT', default='http://localhost:9000')
AWS_S3_REGION_NAME = env('S3_REGION', default='us-east-1')
AWS_DEFAULT_ACL = 'private'
AWS_S3_FILE_OVERWRITE = False
AWS_QUERYSTRING_AUTH = True
AWS_QUERYSTRING_EXPIRE = 3600

# ══════════════════════════════════════════
# ELASTICSEARCH
# ══════════════════════════════════════════
ELASTICSEARCH_URL = env('ELASTICSEARCH_URL', default='http://localhost:9200')

# ══════════════════════════════════════════
# ML SERVICES
# ══════════════════════════════════════════
ML_DETECTION_SERVICE_URL = env('ML_DETECTION_URL', default='http://localhost:8010')
ML_HUMANIZER_SERVICE_URL = env('ML_HUMANIZER_URL', default='http://localhost:8020')
ML_MEDIA_SERVICE_URL = env('ML_MEDIA_URL', default='http://localhost:8030')
ML_REQUEST_TIMEOUT = 30
ML_MAX_RETRIES = 3

_ml_logger = logging.getLogger(__name__)
if ML_DETECTION_SERVICE_URL == 'http://localhost:8010':
    _ml_logger.warning('ML_DETECTION_URL is using default localhost — ensure ML services are reachable.')
if ML_HUMANIZER_SERVICE_URL == 'http://localhost:8020':
    _ml_logger.warning('ML_HUMANIZER_URL is using default localhost — ensure ML services are reachable.')
if ML_MEDIA_SERVICE_URL == 'http://localhost:8030':
    _ml_logger.warning('ML_MEDIA_URL is using default localhost — ensure ML services are reachable.')

# ══════════════════════════════════════════
# EMAIL
# ══════════════════════════════════════════
EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
EMAIL_HOST = env('EMAIL_HOST', default='smtp.sendgrid.net')
EMAIL_PORT = env.int('EMAIL_PORT', default=587)
EMAIL_USE_TLS = True
EMAIL_HOST_USER = env('EMAIL_USER', default='')
EMAIL_HOST_PASSWORD = env('EMAIL_PASSWORD', default='')
DEFAULT_FROM_EMAIL = env('DEFAULT_FROM_EMAIL', default='noreply@detex.ai')

# ══════════════════════════════════════════
# STRIPE
# ══════════════════════════════════════════
STRIPE_SECRET_KEY = env('STRIPE_SECRET_KEY', default='')
STRIPE_PUBLISHABLE_KEY = env('STRIPE_PUBLISHABLE_KEY', default='')
STRIPE_WEBHOOK_SECRET = env('STRIPE_WEBHOOK_SECRET', default='')

_stripe_logger = logging.getLogger(__name__)
if not STRIPE_SECRET_KEY:
    _stripe_logger.warning('STRIPE_SECRET_KEY is not set — payment processing will not work.')

# ══════════════════════════════════════════
# PAYME / CLICK (Uzbekistan)
# ══════════════════════════════════════════
PAYME_MERCHANT_ID = env('PAYME_MERCHANT_ID', default='')
PAYME_SECRET_KEY = env('PAYME_SECRET_KEY', default='')
CLICK_MERCHANT_ID = env('CLICK_MERCHANT_ID', default='')
CLICK_SECRET_KEY = env('CLICK_SECRET_KEY', default='')

# ══════════════════════════════════════════
# OAUTH
# ══════════════════════════════════════════
GOOGLE_CLIENT_ID = env('GOOGLE_CLIENT_ID', default='')
GOOGLE_CLIENT_SECRET = env('GOOGLE_CLIENT_SECRET', default='')
TELEGRAM_BOT_TOKEN = env('TELEGRAM_BOT_TOKEN', default='')

# ══════════════════════════════════════════
# OPENAPI (drf-spectacular)
# ══════════════════════════════════════════
SPECTACULAR_SETTINGS = {
    'TITLE': 'Detex API',
    'DESCRIPTION': 'The Gold Standard in AI Detection — Public API',
    'VERSION': '1.0.0',
    'SERVE_INCLUDE_SCHEMA': False,
    'SCHEMA_PATH_PREFIX': '/api/v1/',
    'COMPONENT_SPLIT_REQUEST': True,
}

# ══════════════════════════════════════════
# INTERNATIONALIZATION
# ══════════════════════════════════════════
LANGUAGE_CODE = 'en'
LANGUAGES = [
    ('en', 'English'),
    ('ru', 'Русский'),
    ('uz', "O'zbekcha"),
]
USE_I18N = True
USE_L10N = True
USE_TZ = True
TIME_ZONE = 'UTC'

# ══════════════════════════════════════════
# STATIC & MEDIA
# ══════════════════════════════════════════
STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

# ══════════════════════════════════════════
# SECURITY
# ══════════════════════════════════════════
AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator', 'OPTIONS': {'min_length': 8}},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# ══════════════════════════════════════════
# FRONTEND URL
# ══════════════════════════════════════════
FRONTEND_URL = env('FRONTEND_URL', default='http://localhost:3000')

# ══════════════════════════════════════════
# DETEX-SPECIFIC SETTINGS
# ══════════════════════════════════════════
DETEX_MIN_TEXT_LENGTH = 50
DETEX_MAX_TEXT_LENGTH = 100000
DETEX_MAX_FILE_SIZE_MB = 50
DETEX_MAX_MEDIA_SIZE_MB = 500
DETEX_SUPPORTED_TEXT_FORMATS = ['txt', 'pdf', 'docx', 'doc', 'rtf', 'md', 'odt']
DETEX_SUPPORTED_IMAGE_FORMATS = ['jpg', 'jpeg', 'png', 'webp', 'tiff', 'bmp']
DETEX_SUPPORTED_AUDIO_FORMATS = ['mp3', 'wav', 'ogg', 'flac', 'm4a', 'aac']
DETEX_SUPPORTED_VIDEO_FORMATS = ['mp4', 'avi', 'mov', 'webm', 'mkv']
DETEX_DETECTION_WEIGHTS = {
    'statistical': 0.15,
    'binoculars': 0.25,
    'classifier': 0.35,
    'paraphrase': 0.20,
    'internet_search': 0.05,
}
DETEX_DOCUMENT_THRESHOLD = 0.15
DETEX_HUMANIZER_MAX_ITERATIONS = 3
DETEX_HUMANIZER_TARGET_SCORE = 0.20

# ══════════════════════════════════════════
# LOGGING
# ══════════════════════════════════════════
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'verbose': {
            'format': '{levelname} {asctime} {module} {process:d} {thread:d} {message}',
            'style': '{',
        },
        'simple': {
            'format': '{levelname} {asctime} {module} {message}',
            'style': '{',
        },
    },
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
            'formatter': 'simple',
        },
    },
    'root': {
        'handlers': ['console'],
        'level': 'INFO',
    },
    'loggers': {
        'django': {
            'handlers': ['console'],
            'level': 'INFO',
            'propagate': False,
        },
        'apps': {
            'handlers': ['console'],
            'level': 'DEBUG',
            'propagate': False,
        },
        'celery': {
            'handlers': ['console'],
            'level': 'INFO',
            'propagate': False,
        },
    },
}
