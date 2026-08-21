from datetime import date, timedelta

from django.contrib.auth.models import User
from django.db.models import Count, DecimalField, Q, Sum, Value
from django.db.models.functions import Coalesce, TruncDay, TruncMonth, TruncWeek
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from ..models import (
    Agency,
    Comment,
    ContactMessage,
    Deal,
    Inquiry,
    JobApplication,
    Property,
    PropertyValuation,
    Testimonial,
    VisitRequest,
)

PERIODS = [
    ('today', _('Sot'), 1),
    ('7d', _('7 ditë'), 7),
    ('30d', _('30 ditë'), 30),
    ('3m', _('3 muaj'), 90),
    ('6m', _('6 muaj'), 180),
    ('12m', _('12 muaj'), 365),
]

PERIOD_DAYS = {key: days for key, _label, days in PERIODS}

MONEY = Coalesce(Sum('price'), Value(0), output_field=DecimalField())


class Period:

    def __init__(self, key, start, end):
        self.key = key
        self.start = start
        self.end = end

    @property
    def days(self):
        return (self.end - self.start).days + 1

    @property
    def previous(self):
        length = timedelta(days=self.days)
        return Period(self.key, self.start - length, self.start - timedelta(days=1))

    @property
    def bucket(self):
        if self.days <= 45:
            return 'day'
        if self.days <= 180:
            return 'week'
        return 'month'

    @property
    def trunc(self):
        return {'day': TruncDay, 'week': TruncWeek, 'month': TruncMonth}[self.bucket]

    def buckets(self):
        points = []
        if self.bucket == 'month':
            cursor = self.start.replace(day=1)
            while cursor <= self.end:
                points.append(cursor)
                cursor = (cursor.replace(day=28) + timedelta(days=4)).replace(day=1)
            return points

        step = timedelta(weeks=1) if self.bucket == 'week' else timedelta(days=1)
        cursor = self.start
        if self.bucket == 'week':
            cursor = self.start - timedelta(days=self.start.weekday())
        while cursor <= self.end:
            points.append(cursor)
            cursor += step
        return points

    def label_for(self, value):
        if self.bucket == 'month':
            return value.strftime('%b %Y')
        return value.strftime('%d %b')

    @classmethod
    def resolve(cls, request):
        today = timezone.localdate()
        key = request.GET.get('period', '30d')

        if key == 'custom':
            start = parse_date(request.GET.get('from'))
            end = parse_date(request.GET.get('to'))
            if start and end and start <= end:
                return cls('custom', start, end)
            key = '30d'

        if key not in PERIOD_DAYS:
            key = '30d'

        return cls(key, today - timedelta(days=PERIOD_DAYS[key] - 1), today)


def parse_date(raw):
    if not raw:
        return None
    try:
        parts = [int(part) for part in str(raw).split('-')]
        return date(*parts)
    except (TypeError, ValueError):
        return None


def format_money(value):
    return '€' + '{:,.0f}'.format(value or 0).replace(',', '.')


def percent_change(current, previous):
    if previous:
        return round((current - previous) / previous * 100, 1)
    return 100.0 if current else 0.0


def within(queryset, field, period):
    return queryset.filter(**{
        field + '__date__gte': period.start,
        field + '__date__lte': period.end,
    })


def bucketed(queryset, field, period, aggregate=None):
    rows = (
        within(queryset, field, period)
        .annotate(slot=period.trunc(field))
        .values('slot')
        .annotate(value=aggregate if aggregate is not None else Count('id'))
        .order_by('slot')
    )

    lookup = {}
    for row in rows:
        slot = row['slot']
        slot = slot.date() if hasattr(slot, 'date') else slot
        lookup[slot] = float(row['value'] or 0)

    labels, values = [], []
    for point in period.buckets():
        labels.append(period.label_for(point))
        values.append(lookup.get(point, 0))
    return labels, values
