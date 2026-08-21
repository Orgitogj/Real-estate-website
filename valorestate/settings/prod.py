from django.core.exceptions import ImproperlyConfigured
from decouple import config

from .base import *  # noqa: F401,F403
from .base import BASE_DIR, SECRET_KEY

DEBUG = False

if not SECRET_KEY or SECRET_KEY.startswith('django-insecure-'):
    raise ImproperlyConfigured(
        'SECRET_KEY must be set to a real value in the environment for production. '
        'Generate one with: python -c '
        '"from django.core.management.utils import get_random_secret_key as g; print(g())"'
    )

STATICFILES_DIRS = [BASE_DIR / 'static']

SECURE_SSL_REDIRECT = config('SECURE_SSL_REDIRECT', default=True, cast=bool)
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_HSTS_SECONDS = 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True

CSRF_TRUSTED_ORIGINS = config(
    'CSRF_TRUSTED_ORIGINS',
    default='',
    cast=lambda value: [origin.strip() for origin in value.split(',') if origin.strip()],
)

STORAGES = {
    'default': {'BACKEND': 'django.core.files.storage.FileSystemStorage'},
    'staticfiles': {'BACKEND': 'django.contrib.staticfiles.storage.ManifestStaticFilesStorage'},
}
