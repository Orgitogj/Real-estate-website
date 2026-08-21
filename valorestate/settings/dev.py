from .base import *  # noqa: F401,F403
from .base import BASE_DIR

DEBUG = True
ALLOWED_HOSTS = ['127.0.0.1', 'localhost', 'testserver', '0.0.0.0']

STATICFILES_DIRS = [BASE_DIR / 'static']

INTERNAL_IPS = ['127.0.0.1']
