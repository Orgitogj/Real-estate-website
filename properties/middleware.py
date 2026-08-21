from django.conf import settings


def _build_csp(directives):
    return '; '.join(
        f"{name} {' '.join(sources)}" for name, sources in directives.items() if sources
    )


class SecurityHeadersMiddleware:
    """Adds the response headers Django does not ship defaults for.

    Content-Security-Policy is the important one: it is the second line of
    defence behind upload validation, so a file that somehow lands in MEDIA_ROOT
    with an HTML content type still cannot run scripts against our origin.
    """

    def __init__(self, get_response):
        self.get_response = get_response
        self.csp = _build_csp(getattr(settings, 'CSP_DIRECTIVES', {}))

    def __call__(self, request):
        response = self.get_response(request)

        if self.csp and 'Content-Security-Policy' not in response:
            response['Content-Security-Policy'] = self.csp

        response.setdefault('Permissions-Policy', 'geolocation=(self), microphone=(), camera=()')
        response.setdefault('Cross-Origin-Opener-Policy', 'same-origin')

        if request.path.startswith(settings.MEDIA_URL):
            response['X-Content-Type-Options'] = 'nosniff'
            response['Content-Disposition'] = 'inline'
            response['Content-Security-Policy'] = "default-src 'none'; img-src 'self'; sandbox"

        return response
