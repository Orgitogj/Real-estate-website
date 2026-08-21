from decouple import config

_ENV = config('DJANGO_ENV', default='dev').lower()

if _ENV in ('prod', 'production'):
    from .prod import *  # noqa: F401,F403
else:
    from .dev import *  # noqa: F401,F403
