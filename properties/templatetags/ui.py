from urllib.parse import urlencode

from django import template
from django.conf import settings
from django.urls import translate_url
from django.utils.safestring import mark_safe

register = template.Library()

CURRENCY_SYMBOLS = {'EUR': '€', 'USD': '$', 'ALL': 'L'}


@register.filter
def money(value, currency='EUR'):
    if value in (None, ''):
        return '—'
    try:
        amount = float(value)
    except (TypeError, ValueError):
        return value

    symbol = CURRENCY_SYMBOLS.get(currency, currency)
    formatted = f'{amount:,.0f}'.replace(',', '.')
    return f'{symbol}{formatted}'


@register.filter
def compact(value):
    try:
        number = float(value)
    except (TypeError, ValueError):
        return value
    if number >= 1_000_000:
        return f'{number / 1_000_000:.1f}M'.replace('.0M', 'M')
    if number >= 1_000:
        return f'{number / 1_000:.1f}K'.replace('.0K', 'K')
    return f'{number:.0f}'


@register.filter
def get_item(mapping, key):
    if hasattr(mapping, 'get'):
        return mapping.get(key)
    return None


@register.filter
def in_csv(value, options):
    return str(value) in [item.strip() for item in options.split(',')]


@register.filter
def initials(value):
    parts = str(value or '').split()
    return ''.join(part[0].upper() for part in parts[:2]) or '?'


@register.simple_tag(takes_context=True)
def query_replace(context, **kwargs):
    request = context.get('request')
    params = request.GET.copy() if request else {}
    for key, value in kwargs.items():
        if value in (None, ''):
            params.pop(key, None)
        else:
            params[key] = value
    if 'page' not in kwargs:
        params.pop('page', None)
    encoded = params.urlencode() if hasattr(params, 'urlencode') else urlencode(params)
    return f'?{encoded}' if encoded else ''


@register.simple_tag(takes_context=True)
def page_url(context, page_number):
    request = context.get('request')
    params = request.GET.copy() if request else {}
    params['page'] = page_number
    encoded = params.urlencode()
    return f'?{encoded}'


@register.simple_tag
def readonly_attrs(access, extra=''):
    if access is not None and getattr(access, 'can_modify', False):
        return ''
    return mark_safe(f'disabled aria-disabled="true" tabindex="-1" {extra}')


@register.simple_tag
def readonly_class(access, base='btn'):
    if access is not None and getattr(access, 'can_modify', False):
        return base
    return f'{base} read-only-action'


@register.filter
def status_tone(status):
    tones = {
        'available': 'success', 'for_rent': 'info', 'sold': 'danger',
        'rented': 'muted', 'reserved': 'warning',
        'new': 'gold', 'contacted': 'info', 'qualified': 'success',
        'closed': 'muted', 'archived': 'muted',
        'pending': 'warning', 'confirmed': 'success', 'rejected': 'danger',
        'completed': 'success', 'approved': 'success',
        'active': 'success', 'inactive': 'muted', 'potential': 'info', 'lost': 'danger',
        'paid': 'success', 'partial': 'warning', 'overdue': 'danger',
        'draft': 'muted', 'published': 'success',
        'read': 'info', 'replied': 'success', 'spam': 'danger',
        'reviewing': 'info', 'interview': 'gold', 'accepted': 'success', 'sent': 'success',
        'cancelled': 'danger',
    }
    return tones.get(status, 'muted')


@register.inclusion_tag('components/field.html')
def field(bound_field, icon=None, wrapper_class=''):
    return {'field': bound_field, 'icon': icon, 'wrapper_class': wrapper_class}


@register.inclusion_tag('components/pagination.html', takes_context=True)
def pagination(context, page_obj, querystring=''):
    return {
        'page_obj': page_obj,
        'querystring': querystring,
        'request': context.get('request'),
    }


@register.inclusion_tag('components/property_card.html', takes_context=True)
def property_card(context, property, favorite_ids=None, compact_mode=False):
    favorite_ids = favorite_ids if favorite_ids is not None else context.get('favorite_ids') or set()
    return {
        'property': property,
        'is_favorite': property.pk in favorite_ids,
        'compact_mode': compact_mode,
        'request': context.get('request'),
        'user': context.get('user'),
    }


@register.inclusion_tag('components/agent_card.html')
def agent_card(agent, show_agency=True):
    return {'agent': agent, 'show_agency': show_agency}


@register.inclusion_tag('components/agency_card.html')
def agency_card(agency):
    return {'agency': agency}


@register.inclusion_tag('components/stat_card.html')
def stat_card(label, value, icon='fa-chart-simple', tone='default', hint=''):
    return {'label': label, 'value': value, 'icon': icon, 'tone': tone, 'hint': hint}


@register.inclusion_tag('components/empty_state.html')
def empty_state(title, message='', icon='fa-folder-open', action_url='', action_label=''):
    return {
        'title': title, 'message': message, 'icon': icon,
        'action_url': action_url, 'action_label': action_label,
    }


@register.simple_tag(takes_context=True)
def canonical_url(context):
    """Absolute URL of the current page, without the query string."""
    request = context.get('request')
    if not request:
        return ''
    return request.build_absolute_uri(request.path)


@register.simple_tag(takes_context=True)
def alternate_urls(context):
    """(language_code, absolute_url) for every language this page exists in.

    Uses translate_url so it works for detail pages with captured arguments,
    which a plain {% url %} in the template could not reconstruct.
    """
    request = context.get('request')
    if not request:
        return []

    alternates = []
    for code, _name in settings.LANGUAGES:
        try:
            path = translate_url(request.path, code)
        except Exception:
            continue
        alternates.append((code, request.build_absolute_uri(path)))
    return alternates


@register.simple_tag(takes_context=True)
def absolute_static(context, path):
    """Absolute URL for a static file — Open Graph images cannot be relative."""
    from django.templatetags.static import static

    request = context.get('request')
    url = static(path)
    return request.build_absolute_uri(url) if request else url
