from django.db.models import Count, DecimalField, Sum, Value
from django.db.models.functions import Coalesce
from django.utils.translation import gettext_lazy as _

from ..models import Deal, Property
from .analytics import MONEY, bucketed, percent_change, within


def kpi(key, icon, label, total, current, previous, spark, url='', money=False):
    return {
        'key': key,
        'icon': icon,
        'label': label,
        'total': total,
        'new': current,
        'delta': percent_change(current, previous),
        'spark': spark,
        'money': money,
        'url': url,
    }


def count_pair(queryset, field, period):
    return (
        within(queryset, field, period).count(),
        within(queryset, field, period.previous).count(),
    )


def money_pair(queryset, field, period):
    return (
        float(within(queryset, field, period).aggregate(v=MONEY)['v'] or 0),
        float(within(queryset, field, period.previous).aggregate(v=MONEY)['v'] or 0),
    )


def counted_kpi(key, icon, label, queryset, field, period, url='', total=None):
    current, previous = count_pair(queryset, field, period)
    _labels, spark = bucketed(queryset, field, period)
    return kpi(
        key, icon, label,
        queryset.count() if total is None else total,
        current, previous, spark, url,
    )


def money_kpi(key, icon, label, queryset, field, period, url=''):
    current, previous = money_pair(queryset, field, period)
    _labels, spark = bucketed(queryset, field, period, MONEY)
    return kpi(
        key, icon, label,
        float(queryset.aggregate(v=MONEY)['v'] or 0),
        current, previous, spark, url, money=True,
    )


def property_activity(period, properties):
    labels, added = bucketed(properties, 'created_at', period)
    _labels, sold = bucketed(properties.filter(status='sold'), 'updated_at', period)
    _labels, rented = bucketed(properties.filter(status='rented'), 'updated_at', period)
    return {
        'labels': labels,
        'series': [
            {'label': str(_('Të shtuara')), 'data': added},
            {'label': str(_('Të shitura')), 'data': sold},
            {'label': str(_('Me qira')), 'data': rented},
        ],
    }


def revenue(period, deals, metric='volume'):
    if metric == 'transactions':
        labels, data = bucketed(deals, 'created_at', period)
        title = _('Transaksione')
    elif metric == 'sales':
        labels, data = bucketed(deals.filter(type=Deal.TYPE_SALE), 'created_at', period)
        title = _('Shitje')
    elif metric == 'rentals':
        labels, data = bucketed(deals.filter(type=Deal.TYPE_RENT), 'created_at', period)
        title = _('Qira')
    else:
        metric = 'volume'
        labels, data = bucketed(deals, 'created_at', period, MONEY)
        title = _('Vlera e transaksioneve')

    return {
        'labels': labels,
        'metric': metric,
        'money': metric == 'volume',
        'series': [{'label': str(title), 'data': data}],
    }


def status_distribution(properties):
    labels = dict(Property.STATUS_CHOICES)
    rows = properties.values('status').annotate(total=Count('id')).order_by('-total')
    return {
        'total': properties.count(),
        'labels': [str(labels.get(row['status'], row['status'])) for row in rows],
        'data': [row['total'] for row in rows],
    }


def type_distribution(properties):
    labels = dict(Property.TYPE_CHOICES)
    rows = properties.values('type').annotate(total=Count('id')).order_by('-total')
    return {
        'labels': [str(labels.get(row['type'], row['type'])) for row in rows],
        'data': [row['total'] for row in rows],
    }


def transaction_split(properties):
    labels = dict(Property.TRANSACTION_CHOICES)
    rows = properties.values('transaction').annotate(total=Count('id')).order_by('-total')
    return {
        'labels': [str(labels.get(row['transaction'], row['transaction'])) for row in rows],
        'data': [row['total'] for row in rows],
    }


def location_ranking(properties, limit=8):
    rows = (
        properties.exclude(city='')
        .values('city')
        .annotate(total=Count('id'))
        .order_by('-total')[:limit]
    )
    return {
        'labels': [row['city'] for row in rows],
        'data': [row['total'] for row in rows],
    }


def lead_funnel(inquiries):
    from ..models import Inquiry

    labels = dict(Inquiry.STATUS_CHOICES)
    rows = inquiries.values('status').annotate(total=Count('id')).order_by('-total')
    return {
        'labels': [str(labels.get(row['status'], row['status'])) for row in rows],
        'data': [row['total'] for row in rows],
    }


def leads_over_time(period, inquiries, visits):
    labels, lead_data = bucketed(inquiries, 'created_at', period)
    _labels, visit_data = bucketed(visits, 'created_at', period)
    return {
        'labels': labels,
        'series': [
            {'label': str(_('Kërkesa')), 'data': lead_data},
            {'label': str(_('Vizita')), 'data': visit_data},
        ],
    }


def agent_ranking(agents, metric='properties', limit=8):
    from django.db.models import Q

    annotations = {
        'properties': Count('property', distinct=True),
        'active': Count('property', filter=Q(property__available=True), distinct=True),
        'sold': Count('property', filter=Q(property__status='sold'), distinct=True),
        'leads': Count('inquiries', distinct=True),
        'volume': Coalesce(Sum('deals__price'), Value(0), output_field=DecimalField()),
    }
    if metric not in annotations:
        metric = 'properties'

    rows = (
        agents.annotate(score=annotations[metric])
        .filter(score__gt=0)
        .order_by('-score')[:limit]
    )
    return {
        'metric': metric,
        'money': metric == 'volume',
        'labels': [agent.full_name for agent in rows],
        'data': [float(agent.score) for agent in rows],
    }


def views_ranking(properties, limit=8):
    rows = properties.filter(views_count__gt=0).order_by('-views_count')[:limit]
    return {
        'labels': [item.title[:36] for item in rows],
        'data': [item.views_count for item in rows],
    }
