from django.core.exceptions import ImproperlyConfigured
from decouple import Csv, config

from .base import *  # noqa: F401,F403

DEBUG = False

SECRET_KEY = config('SECRET_KEY')
if not str(SECRET_KEY).strip():
    raise ImproperlyConfigured(
        'SECRET_KEY має бути задано в оточенні непорожнім значенням.'
    )

ALLOWED_HOSTS = config('ALLOWED_HOSTS', cast=Csv())

SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
USE_X_FORWARDED_HOST = True
# HTTP-тест по IP: False у .env. Після SSL лишити редірект вимкненим — TLS у nginx.
SESSION_COOKIE_SECURE = config('SESSION_COOKIE_SECURE', default=True, cast=bool)
CSRF_COOKIE_SECURE = config('CSRF_COOKIE_SECURE', default=True, cast=bool)
SECURE_SSL_REDIRECT = config('SECURE_SSL_REDIRECT', default=False, cast=bool)
CSRF_TRUSTED_ORIGINS = config('CSRF_TRUSTED_ORIGINS', default='', cast=Csv())
SESSION_COOKIE_SAMESITE = 'Lax'
CSRF_COOKIE_SAMESITE = 'Lax'
SECURE_BROWSER_XSS_FILTER = True
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = 'DENY'
# HSTS не вмикати, доки HTTPS стабільно працює. SECURE_HSTS_SECONDS лишається 0.

# Прод завжди індексується. Локально auto-noindex лишається в develop/base.
SEO_ALLOW_INDEXING = True

# Канонічний origin: PUBLIC_SITE_URL з env, інакше https://<перший ALLOWED_HOSTS>
_public = config('PUBLIC_SITE_URL', default='').rstrip('/')
if _public:
    PUBLIC_SITE_URL = _public
else:
    _host = next(
        (h.strip() for h in ALLOWED_HOSTS if h and h not in ('*', 'localhost', '127.0.0.1')),
        '',
    )
    PUBLIC_SITE_URL = f'https://{_host}' if _host else ''

database_url = config('DATABASE_URL', default='')
if database_url:
    # postgres://user:pass@host:5432/db
    import urllib.parse as urlparse

    url = urlparse.urlparse(database_url)
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.postgresql',
            'NAME': url.path[1:],
            'USER': url.username,
            'PASSWORD': url.password,
            'HOST': url.hostname,
            'PORT': url.port or 5432,
        }
    }
