"""Request helpers shared by the view packages."""

from django.conf import settings
from django.utils.http import url_has_allowed_host_and_scheme


def client_ip(request):
    """Best-effort client IP.

    X-Forwarded-For is attacker-controlled unless a proxy in front of us
    overwrites it, so it is only consulted when TRUST_PROXY_HEADERS says such a
    proxy exists. Otherwise a spammer could rotate the header on every request
    and walk straight through the rate limiter.
    """
    if getattr(settings, 'TRUST_PROXY_HEADERS', False):
        forwarded = request.META.get('HTTP_X_FORWARDED_FOR')
        if forwarded:
            return forwarded.split(',')[0].strip()
    return request.META.get('REMOTE_ADDR')


def safe_redirect_target(request, candidate, fallback):
    """Return `candidate` only when it points back at this site."""
    if candidate and url_has_allowed_host_and_scheme(
        candidate,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        return candidate
    return fallback


def safe_next(request, fallback):
    """The `next` parameter from POST or GET, validated against open redirects."""
    return safe_redirect_target(
        request, request.POST.get('next') or request.GET.get('next'), fallback
    )


def safe_referer(request, fallback):
    """The Referer header, validated against open redirects."""
    return safe_redirect_target(request, request.META.get('HTTP_REFERER'), fallback)


def page_meta(request, title, description='', image_url=None, kind='website'):
    """Context for components/_seo.html.

    Detail pages are the ones that actually get shared, so they should describe
    themselves rather than fall back to the generic site-wide values.
    """
    if image_url and not image_url.startswith(('http://', 'https://')):
        image_url = request.build_absolute_uri(image_url)

    return {
        'og_title': title,
        'og_description': (description or '').strip()[:300],
        'og_image': image_url or '',
        'og_type': kind,
    }
