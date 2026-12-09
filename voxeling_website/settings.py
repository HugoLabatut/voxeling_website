"""
-> Gestionara - settings.py
-> Django settings (one site, one database, one .env)
-> Copyright (c) Voxeling. All rights reserved.
"""

from pathlib import Path
import os
from django.core.exceptions import ImproperlyConfigured
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = os.environ["DJANGO_SECRET_KEY"]

# SECURITY WARNING: don't run with debug turned on in production!
DEBUG = os.environ.get("DEBUG_STATE", "false").lower() == "true"

def env_list(name, default=""):
    # An empty variable falls back to the default
    return [item.strip() for item in (os.environ.get(name) or default).split(",") if item.strip()]

# Comma-separated domains: exemple.fr,www.exemple.fr
ALLOWED_HOSTS = env_list("ALLOWED_HOSTS", "localhost,127.0.0.1")

# The site domains over HTTPS, excluding IPs and localhost
CSRF_TRUSTED_ORIGINS = [
    f"https://{host.lstrip('.')}" for host in ALLOWED_HOSTS
    if host not in ("localhost", "127.0.0.1", "*") and not host.replace(".", "").isdigit()
]

MAILERS = {
    "default": {
        "BACKEND": "django.core.mail.backends.smtp.EmailBackend",
        "OPTIONS": {
            "host": os.environ["SMTP_HOST"],
            "port": int(os.environ.get("SMTP_PORT", "587")),
            "username": os.environ["SMTP_USERNAME"],
            "password": os.environ["SMTP_PASSWORD"],
            "use_tls": os.environ.get("SMTP_USE_TLS", "true").lower() == "true",
            "use_ssl": os.environ.get("SMTP_USE_SSL", "false").lower() == "true",
            "timeout": int(os.environ.get("SMTP_TIMEOUT", "10")),
        },
    },
}

DEFAULT_FROM_EMAIL = os.environ["EMAIL_HOST_USER"]
CONTACT_EMAIL = os.environ.get("CONTACT_EMAIL", DEFAULT_FROM_EMAIL)

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'voxeling_main',
    'django_vite',
    'rest_framework'
]

# Comma-separated folder names from modules/. A module's code only runs if listed here (see docs/modules.md).
GESTIONARA_MODULES = [
    name.strip() for name in os.environ.get("GESTIONARA_MODULES", "").split(",") if name.strip()
]
for module_name in GESTIONARA_MODULES:
    if not module_name.isidentifier() or not module_name.islower():
        raise ImproperlyConfigured(f"GESTIONARA_MODULES : « {module_name} » n'est pas un nom de module.")
INSTALLED_APPS += [f"modules.{module_name}" for module_name in GESTIONARA_MODULES]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.locale.LocaleMiddleware',
    'voxeling_main.languages.LanguageMiddleware',
    'voxeling_main.modules.middleware.ModuleMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    'voxeling_main.analytics.PageViewMiddleware',
]

ROOT_URLCONF = 'voxeling_website.urls'

# Per-installation theme: its templates/ and static/ take precedence over the project's,
# e.g. templates/gestionara/login.html or static/gestionara/auth.css
GESTIONARA_THEME_DIR = Path(os.environ["GESTIONARA_THEME_DIR"]).expanduser() if os.environ.get("GESTIONARA_THEME_DIR") else None

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [
            *([GESTIONARA_THEME_DIR / "templates"] if GESTIONARA_THEME_DIR else []),
            BASE_DIR / "templates"
        ],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'voxeling_main.context_processors.site_menus',
                'voxeling_main.context_processors.site_style',
                'voxeling_main.context_processors.site_languages',
                'voxeling_main.context_processors.site_modules',
            ],
        },
    },
]

WSGI_APPLICATION = 'voxeling_website.wsgi.application'


DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': os.environ['DB_NAME'],
        'USER': os.environ['DB_USER'],
        'PASSWORD': os.environ['DB_PASSWORD'],
        'HOST': os.environ['DB_HOST'],
        'PORT': os.environ['DB_PORT']
    }
}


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


# The default language has no URL prefix; others have theirs (/en/...)
LANGUAGE_CODE = 'fr'

LANGUAGES = [
    ('fr', 'Français'),
    ('en', 'English'),
]

LOCALE_PATHS = [BASE_DIR / 'locale']

TIME_ZONE = 'UTC'

USE_I18N = True

USE_TZ = True


STATIC_URL = 'static/'

# collectstatic target, served by nginx under /static/
STATIC_ROOT = os.environ.get("STATIC_ROOT") or BASE_DIR / "staticfiles"

# Media library uploads. In production: MEDIA_ROOT=/var/www/<site>-media in .env, served by nginx

MEDIA_URL = "media/"

MEDIA_ROOT = os.environ.get("MEDIA_ROOT") or BASE_DIR / "media"

GESTIONARA_MEDIA_MAX_SIZE = 5 * 1024 * 1024
GESTIONARA_DOCUMENT_MAX_SIZE = 10 * 1024 * 1024

# HTTPS behind the reverse proxy (nginx must send X-Forwarded-Proto),
# so that links sent by e-mail use https://

SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SESSION_COOKIE_SECURE = not DEBUG
CSRF_COOKIE_SECURE = not DEBUG

# nginx already redirects to HTTPS; enable only without that redirect
SECURE_SSL_REDIRECT = os.environ.get("SECURE_SSL_REDIRECT", "false").lower() == "true"
# HSTS duration in seconds (0 = off)
SECURE_HSTS_SECONDS = int(os.environ.get("SECURE_HSTS_SECONDS") or "0")
SECURE_HSTS_INCLUDE_SUBDOMAINS = False

# E-invoicing (see docs/facturation.md)
# Platform credentials key: python manage.py invoicing generate-key
GESTIONARA_ENCRYPTION_KEY = os.environ.get("GESTIONARA_ENCRYPTION_KEY", "")
# Voxeling's OAuth app on developers.qonto.com
QONTO_CLIENT_ID = os.environ.get("QONTO_CLIENT_ID", "")
QONTO_CLIENT_SECRET = os.environ.get("QONTO_CLIENT_SECRET", "")
QONTO_OAUTH_URL = os.environ.get("QONTO_OAUTH_URL", "https://oauth.qonto.com")
QONTO_API_URL = os.environ.get("QONTO_API_URL", "https://thirdparty.qonto.com")

GESTIONARA_DIST_DIR = BASE_DIR / "gestionara" / "dist"

# Back office build, copied into STATIC_ROOT by collectstatic
STATICFILES_DIRS = [
    *([GESTIONARA_THEME_DIR / "static"] if GESTIONARA_THEME_DIR else []),
    GESTIONARA_DIST_DIR
]

DJANGO_VITE = {
    "default": {
        "dev_mode": DEBUG,
        "dev_server_host": "localhost",
        "dev_server_port": 5173,
        "manifest_path": GESTIONARA_DIST_DIR / ".vite" / "manifest.json"
    }
}


# Session only: no HTTP Basic authentication on the API

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework.authentication.SessionAuthentication"
    ],
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAuthenticated"
    ],
    "DEFAULT_THROTTLE_CLASSES": [
        "rest_framework.throttling.UserRateThrottle"
    ],
    "DEFAULT_THROTTLE_RATES": {
        "user": "120/min"
    }
}


# Shared by all gunicorn workers: login lockouts, rate limits, invoice issuing lock.
# The table is created by migration 0012.
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.db.DatabaseCache",
        "LOCATION": "gestionara_cache",
    }
}

AUTHENTICATION_BACKENDS = ["voxeling_main.security.ThrottledModelBackend"]

LOGIN_URL = "gestionara-login"
LOGIN_REDIRECT_URL = "gestionara"
LOGOUT_REDIRECT_URL = "gestionara-login"
