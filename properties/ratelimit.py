"""Cache-backed request throttling.

Deliberately small: the app has no Redis dependency by default, so this leans on
whatever CACHES points at. With the LocMemCache default the counters are
per-process, which is fine for a single worker but means a multi-worker
deployment must set REDIS_URL for the limits to be enforced globally.
"""

import logging
from functools import wraps

from django.conf import settings
from django.core.cache import cache
from django.shortcuts import render
from django.utils.translation import gettext as _

from .http import client_ip

logger = logging.getLogger(__name__)

UNSAFE_METHODS = {'POST', 'PUT', 'PATCH', 'DELETE'}


def _key(scope, identifier):
    return f'ratelimit:{scope}:{identifier}'


def hit(scope, identifier, limit, window):
    """Count one request. Returns True when the caller is over the limit."""
    if not getattr(settings, 'RATELIMIT_ENABLED', True):
        return False

    key = _key(scope, identifier)
    try:
        added = cache.add(key, 1, window)
        count = 1 if added else cache.incr(key)
    except ValueError:
        cache.set(key, 1, window)
        count = 1
    except Exception as exc:
        logger.warning('Rate limit check failed for %s: %s', scope, exc)
        return False

    return count > limit


def reset(scope, identifier):
    """Clear a counter — call after a successful login so a legitimate user
    who fumbled their password a few times is not left throttled."""
    try:
        cache.delete(_key(scope, identifier))
    except Exception:  # pragma: no cover - cache backend down
        pass


def rate_limit(scope, rate=None, setting=None, methods=UNSAFE_METHODS):
    """Throttle a view by client IP.

    Renders errors/429.html with a 429 status instead of raising, so a throttled
    visitor gets a readable page rather than a stack trace.
    """

    def decorator(view_func):
        @wraps(view_func)
        def _wrapped(request, *args, **kwargs):
            if request.method in methods:
                limit, window = rate or getattr(settings, setting, (5, 600))
                if hit(scope, client_ip(request), limit, window):
                    logger.info(
                        'Rate limit hit: scope=%s ip=%s path=%s',
                        scope, client_ip(request), request.path,
                    )
                    return render(
                        request,
                        'errors/429.html',
                        {
                            'retry_after': window,
                            'message': _(
                                'Keni bërë shumë kërkesa. Ju lutem prisni pak '
                                'para se të provoni përsëri.'
                            ),
                        },
                        status=429,
                    )
            return view_func(request, *args, **kwargs)

        return _wrapped

    return decorator


def login_rate_limit(scope):
    return rate_limit(scope, setting='RATELIMIT_LOGIN')


def public_form_rate_limit(scope):
    return rate_limit(scope, setting='RATELIMIT_PUBLIC_FORM')
