from django.conf import settings
from django.http import HttpResponseRedirect
from django.utils import translation
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST


def language_codes():
    return [code for code, _name in settings.LANGUAGES]


def strip_language_prefix(path):
    for code in language_codes():
        if path == f'/{code}':
            return '/'
        if path.startswith(f'/{code}/'):
            return path[len(code) + 1:]
    return path


def add_language_prefix(path, lang):
    if lang == settings.LANGUAGE_CODE:
        return path
    return f'/{lang}{path}'


@require_POST
def set_language(request):
    lang = request.POST.get('language', '')
    if lang not in language_codes():
        lang = settings.LANGUAGE_CODE

    next_url = request.POST.get('next') or request.META.get('HTTP_REFERER') or '/'

    if not url_has_allowed_host_and_scheme(
        url=next_url,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        next_url = '/'

    if '://' in next_url:
        from urllib.parse import urlsplit
        parts = urlsplit(next_url)
        next_url = parts.path + (f'?{parts.query}' if parts.query else '')

    if not next_url.startswith('/'):
        next_url = '/'

    target = add_language_prefix(strip_language_prefix(next_url), lang)

    translation.activate(lang)
    response = HttpResponseRedirect(target)
    response.set_cookie(
        settings.LANGUAGE_COOKIE_NAME,
        lang,
        max_age=settings.LANGUAGE_COOKIE_AGE,
        samesite='Lax',
    )
    return response
