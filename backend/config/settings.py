
"""
Django settings for config project.
"""

import os
from pathlib import Path
from urllib.parse import urlparse

from django.core.exceptions import ImproperlyConfigured

from dotenv import load_dotenv

# --------------------------------------------------
# BASE DIRECTORY AND ENVIRONMENT
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent

# Load environment variables from backend/.env
# Load environment variables from project root .env
# BASE_DIR is backend/; the .env lives one directory above at the project root.
_env_path = BASE_DIR.parent / '.env'
if not _env_path.exists():
    # Fallback: look for .env inside backend/ itself
    _env_path = BASE_DIR / '.env'
load_dotenv(_env_path)


# --------------------------------------------------
# EMAIL CONFIGURATION - GMAIL SMTP
# --------------------------------------------------

EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
EMAIL_HOST = 'smtp.gmail.com'
EMAIL_PORT = 587
EMAIL_USE_TLS = True
EMAIL_TIMEOUT = 20

EMAIL_HOST_USER = os.getenv('EMAIL_HOST_USER', '')
EMAIL_HOST_PASSWORD = os.getenv('EMAIL_HOST_PASSWORD', '')
DEFAULT_FROM_EMAIL = EMAIL_HOST_USER


# --------------------------------------------------
# SECURITY SETTINGS
# --------------------------------------------------

DEBUG = os.getenv(
    'DJANGO_DEBUG', 'False'
).lower() in {'1', 'true', 'yes', 'on'}

_SECRET_KEY_FALLBACK = 'django-insecure-local-development-only'
SECRET_KEY = os.getenv('DJANGO_SECRET_KEY') or (
    _SECRET_KEY_FALLBACK if DEBUG else None
)
if not SECRET_KEY:
    raise ImproperlyConfigured(
        'DJANGO_SECRET_KEY must be set when DEBUG is disabled.'
    )

ALLOWED_HOSTS = [
    host.strip()
    for host in os.getenv(
        'DJANGO_ALLOWED_HOSTS',
        '127.0.0.1,localhost'
    ).split(',')
    if host.strip()
]

RENDER_EXTERNAL_HOSTNAME = os.getenv('RENDER_EXTERNAL_HOSTNAME')
if RENDER_EXTERNAL_HOSTNAME and RENDER_EXTERNAL_HOSTNAME not in ALLOWED_HOSTS:
    ALLOWED_HOSTS.append(RENDER_EXTERNAL_HOSTNAME)

# Public site URL used for canonical links, the XML sitemap, and as the
# default allowed frontend origin for CORS/CSRF. Set per environment
# (e.g. https://your-frontend.vercel.app in production).
SITE_URL = os.getenv('SITE_URL', 'http://localhost:5173').rstrip('/')

CSRF_TRUSTED_ORIGINS = [
    origin.strip()
    for origin in os.getenv('CSRF_TRUSTED_ORIGINS', '').split(',')
    if origin.strip()
]
for origin in [
    SITE_URL,
    'http://localhost:5173',
    'http://127.0.0.1:5173',
]:
    if origin not in CSRF_TRUSTED_ORIGINS:
        CSRF_TRUSTED_ORIGINS.append(origin)

if RENDER_EXTERNAL_HOSTNAME:
    render_origin = f"https://{RENDER_EXTERNAL_HOSTNAME}"
    if render_origin not in CSRF_TRUSTED_ORIGINS:
        CSRF_TRUSTED_ORIGINS.append(render_origin)

# --------------------------------------------------
# APPLICATIONS
# --------------------------------------------------

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',

    'corsheaders',
    'rest_framework',
    'rest_framework.authtoken',

    'apps.core',
    'apps.ai_agent',
    'apps.support',
    'apps.products',
    'apps.pricing',
    'apps.portfolios',
    'apps.cart',
    'apps.orders',
    'apps.payments',
]


# --------------------------------------------------
# MIDDLEWARE
# --------------------------------------------------

MIDDLEWARE = [
    'corsheaders.middleware.CorsMiddleware',
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',

    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]


# --------------------------------------------------
# URL CONFIGURATION
# --------------------------------------------------

ROOT_URLCONF = 'config.urls'


# --------------------------------------------------
# TEMPLATES
# --------------------------------------------------

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]


# --------------------------------------------------
# WSGI
# --------------------------------------------------

WSGI_APPLICATION = 'config.wsgi.application'


# --------------------------------------------------
# DATABASE CONFIGURATION
# --------------------------------------------------

DATABASE_URL = os.getenv('DATABASE_URL')
DB_ENGINE = os.getenv(
    'DB_ENGINE',
    'django.db.backends.sqlite3'
)

if DATABASE_URL:
    try:
        import dj_database_url
        DATABASES = {
            'default': dj_database_url.parse(DATABASE_URL, conn_max_age=600)
        }
    except Exception:
        from urllib.parse import urlparse
        u = urlparse(DATABASE_URL)
        DATABASES = {
            'default': {
                'ENGINE': 'django.db.backends.postgresql',
                'NAME': u.path.lstrip('/'),
                'USER': u.username or '',
                'PASSWORD': u.password or '',
                'HOST': u.hostname or '',
                'PORT': u.port or 5432,
                'CONN_MAX_AGE': 600,
            }
        }
elif DB_ENGINE == 'django.db.backends.mysql':

    DATABASES = {
        'default': {
            'ENGINE': DB_ENGINE,
            'NAME': os.getenv('DB_NAME', 'devmarket_db'),
            'USER': os.getenv('DB_USER', ''),
            'PASSWORD': os.getenv('DB_PASSWORD', ''),
            'HOST': os.getenv('DB_HOST', '127.0.0.1'),
            'PORT': os.getenv('DB_PORT', '3306'),
            'OPTIONS': {
                'charset': 'utf8mb4',
            },
        }
    }

else:

    DATABASES = {
        'default': {
            'ENGINE': DB_ENGINE,
            'NAME': BASE_DIR / 'db.sqlite3',
        }
    }


# --------------------------------------------------
# PASSWORD VALIDATION
# --------------------------------------------------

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


# --------------------------------------------------
# INTERNATIONALIZATION
# --------------------------------------------------

LANGUAGE_CODE = 'en-us'

TIME_ZONE = 'UTC'

USE_I18N = True

USE_TZ = True


# --------------------------------------------------
# STATIC AND MEDIA FILES
# --------------------------------------------------

STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'
STATICFILES_STORAGE = 'whitenoise.storage.CompressedManifestStaticFilesStorage'

MEDIA_URL = '/media/'

MEDIA_ROOT = BASE_DIR / 'media'


# --------------------------------------------------
# REST FRAMEWORK
# --------------------------------------------------

REST_FRAMEWORK = {

    'DEFAULT_RENDERER_CLASSES': [
        'rest_framework.renderers.JSONRenderer',
    ],

    'DEFAULT_PARSER_CLASSES': [
        'rest_framework.parsers.JSONParser',
    ],

    'DEFAULT_PAGINATION_CLASS': (
        'rest_framework.pagination.PageNumberPagination'
    ),

    'PAGE_SIZE': 12,

    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework.authentication.TokenAuthentication',
        'rest_framework.authentication.SessionAuthentication',
    ],

    'DEFAULT_THROTTLE_RATES': {
        'ai_chat': '20/hour',
        'ai_lead': '5/hour',
        'support_session': '15/hour',
        'support_chat': '30/hour',
        'support_handoff': '5/hour',
        'support_voice': '3/hour',
    },
}

OLLAMA_BASE_URL = os.getenv('OLLAMA_BASE_URL', 'http://localhost:11434').rstrip('/')
OLLAMA_MODEL = os.getenv('OLLAMA_MODEL', 'llama3.2:latest')
try:
    OLLAMA_TIMEOUT = int(os.getenv('OLLAMA_TIMEOUT', '180'))
except ValueError as error:
    raise ImproperlyConfigured('OLLAMA_TIMEOUT must be an integer.') from error
if not 15 <= OLLAMA_TIMEOUT <= 300:
    raise ImproperlyConfigured(
        'OLLAMA_TIMEOUT must be between 15 and 300 seconds.'
    )

OPENAI_API_KEY = os.getenv('OPENAI_API_KEY', '').strip()
OPENAI_API_BASE_URL = os.getenv(
    'OPENAI_API_BASE_URL',
    'https://api.openai.com/v1',
).rstrip('/')
OPENAI_CHAT_MODEL = os.getenv('OPENAI_CHAT_MODEL', 'gpt-4.1-mini')
OPENAI_REALTIME_MODEL = os.getenv('OPENAI_REALTIME_MODEL', 'gpt-live-1.1')
try:
    OPENAI_TIMEOUT = int(os.getenv('OPENAI_TIMEOUT', '30'))
except ValueError as error:
    raise ImproperlyConfigured('OPENAI_TIMEOUT must be an integer.') from error
if not 5 <= OPENAI_TIMEOUT <= 120:
    raise ImproperlyConfigured(
        'OPENAI_TIMEOUT must be between 5 and 120 seconds.'
    )

GOOGLE_SHEETS_API_URL = os.getenv('GOOGLE_SHEETS_API_URL', '').strip()
GOOGLE_SHEETS_API_SHARED_SECRET = os.getenv(
    'GOOGLE_SHEETS_API_SHARED_SECRET',
    '',
).strip()
if bool(GOOGLE_SHEETS_API_URL) != bool(GOOGLE_SHEETS_API_SHARED_SECRET):
    raise ImproperlyConfigured(
        'GOOGLE_SHEETS_API_URL and GOOGLE_SHEETS_API_SHARED_SECRET must be configured together.'
    )
try:
    GOOGLE_SHEETS_API_TIMEOUT = int(
        os.getenv('GOOGLE_SHEETS_API_TIMEOUT', '12')
    )
except ValueError as error:
    raise ImproperlyConfigured(
        'GOOGLE_SHEETS_API_TIMEOUT must be an integer.'
    ) from error
if not 5 <= GOOGLE_SHEETS_API_TIMEOUT <= 30:
    raise ImproperlyConfigured(
        'GOOGLE_SHEETS_API_TIMEOUT must be between 5 and 30 seconds.'
    )
if GOOGLE_SHEETS_API_URL:
    sheets_api_url = urlparse(GOOGLE_SHEETS_API_URL)
    if (
        sheets_api_url.scheme != 'https'
        or sheets_api_url.hostname != 'script.google.com'
        or not sheets_api_url.path.startswith('/macros/s/')
        or not sheets_api_url.path.endswith('/exec')
    ):
        raise ImproperlyConfigured(
            'GOOGLE_SHEETS_API_URL must be an HTTPS Google Apps Script Web App URL.'
        )


# --------------------------------------------------
# CORS CONFIGURATION
# --------------------------------------------------

CORS_ALLOW_ALL_ORIGINS = os.getenv(
    'CORS_ALLOW_ALL_ORIGINS', 'False'
).lower() in {'1', 'true', 'yes', 'on'}
CORS_ALLOW_CREDENTIALS = True

CORS_ALLOWED_ORIGIN_REGEXES = [
    r"^http:\/\/localhost:\d+$",
    r"^http:\/\/127\.0\.0\.1:\d+$",
]

_raw_cors = os.getenv('CORS_ALLOWED_ORIGINS', '')
CORS_ALLOWED_ORIGINS = [
    origin.strip()
    for origin in _raw_cors.split(',')
    if origin.strip()
] if _raw_cors else [
    'http://localhost:5173',
    'http://127.0.0.1:5173',
]

# Allow the public frontend origin (SITE_URL) so the deployed site can
# reach the API. Additional origins can be added via CORS_ALLOWED_ORIGINS.
if SITE_URL and SITE_URL not in CORS_ALLOWED_ORIGINS:
    CORS_ALLOWED_ORIGINS.append(SITE_URL)

CSRF_COOKIE_SAMESITE = os.getenv(
    'CSRF_COOKIE_SAMESITE',
    'Lax' if DEBUG else 'None',
)
CSRF_COOKIE_SECURE = not DEBUG


# --------------------------------------------------
# RAZORPAY CONFIGURATION
# --------------------------------------------------

RAZORPAY_MODE = os.getenv(
    'RAZORPAY_MODE',
    'test'
).lower()


# Test credentials

RAZORPAY_TEST_KEY_ID = os.getenv(
    'RAZORPAY_TEST_KEY_ID',
    ''
) or os.getenv(
    'RAZORPAY_KEY_ID',
    ''
)

RAZORPAY_TEST_KEY_SECRET = os.getenv(
    'RAZORPAY_TEST_KEY_SECRET',
    ''
) or os.getenv(
    'RAZORPAY_KEY_SECRET',
    ''
)

RAZORPAY_TEST_WEBHOOK_SECRET = os.getenv(
    'RAZORPAY_TEST_WEBHOOK_SECRET',
    ''
) or os.getenv(
    'RAZORPAY_WEBHOOK_SECRET',
    ''
)


# Live credentials

RAZORPAY_LIVE_KEY_ID = os.getenv(
    'RAZORPAY_LIVE_KEY_ID',
    ''
) or os.getenv(
    'RAZORPAY_KEY_ID',
    ''
)

RAZORPAY_LIVE_KEY_SECRET = os.getenv(
    'RAZORPAY_LIVE_KEY_SECRET',
    ''
) or os.getenv(
    'RAZORPAY_KEY_SECRET',
    ''
)

RAZORPAY_LIVE_WEBHOOK_SECRET = os.getenv(
    'RAZORPAY_LIVE_WEBHOOK_SECRET',
    ''
) or os.getenv(
    'RAZORPAY_WEBHOOK_SECRET',
    ''
)


# Generic credentials with test-mode fallbacks

RAZORPAY_KEY_ID = os.getenv(
    'RAZORPAY_KEY_ID',
    RAZORPAY_TEST_KEY_ID
)

RAZORPAY_KEY_SECRET = os.getenv(
    'RAZORPAY_KEY_SECRET',
    RAZORPAY_TEST_KEY_SECRET
)

RAZORPAY_WEBHOOK_SECRET = os.getenv(
    'RAZORPAY_WEBHOOK_SECRET',
    RAZORPAY_TEST_WEBHOOK_SECRET
)


# --------------------------------------------------
# WHATSAPP CLOUD API CONFIGURATION
# --------------------------------------------------

WHATSAPP_ACCESS_TOKEN = os.getenv('WHATSAPP_ACCESS_TOKEN', '')
WHATSAPP_PHONE_NUMBER_ID = os.getenv('WHATSAPP_PHONE_NUMBER_ID', '')
WHATSAPP_ADMIN_NUMBER = os.getenv('WHATSAPP_ADMIN_NUMBER', '')
WHATSAPP_PUBLIC_NUMBER = os.getenv('WHATSAPP_PUBLIC_NUMBER', '')
WHATSAPP_APP_SECRET = os.getenv('WHATSAPP_APP_SECRET', '')
WHATSAPP_WEBHOOK_VERIFY_TOKEN = os.getenv('WHATSAPP_WEBHOOK_VERIFY_TOKEN', '')

# Template details – must match exactly what is approved in Meta Business Manager
WHATSAPP_TEMPLATE_NAME = 'devmarket_new_registration'
WHATSAPP_TEMPLATE_LANGUAGE = 'en_US'

# API endpoint (v25.0 as requested)
WHATSAPP_API_URL = (
    'https://graph.facebook.com/v25.0/'
    '{phone_number_id}/messages'
)

# Request timeout in seconds (connect, read)
WHATSAPP_API_TIMEOUT = (10, 20)


# --------------------------------------------------
# LOGGING CONFIGURATION
# --------------------------------------------------

LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'verbose': {
            'format': '[{asctime}] {levelname} {name}: {message}',
            'style': '{',
        },
    },
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
            'formatter': 'verbose',
        },
    },
    'root': {
        'handlers': ['console'],
        'level': 'INFO',
    },
    'loggers': {
        'apps': {
            'handlers': ['console'],
            'level': 'DEBUG' if DEBUG else 'INFO',
            'propagate': False,
        },
    },
}
