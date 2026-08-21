from django.contrib.auth.models import User
from django.db.models import Count, DecimalField, Q, Sum, Value
from django.db.models.functions import Coalesce
from django.urls import reverse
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
from .analytics import PERIODS, bucketed, format_money
from .analytics_builders import (
    counted_kpi,
    location_ranking,
    money_kpi,
    property_activity,
    revenue,
    status_distribution,
    type_distribution,
)

AGENCY_METRICS = [
    ('properties', _('Prona të listuara')),
    ('sold', _('Të shitura')),
    ('rented', _('Me qira')),
    ('transactions', _('Transaksione')),
    ('volume', _('Vlera')),
]


class AnalyticsService:

    @staticmethod
    def periods():
        return PERIODS

    @staticmethod
    def kpis(period):
        return [
            counted_kpi('agencies', 'fa-building-user', _('Agjenci'),
                        Agency.objects.all(), 'created_at', period,
                        reverse('superadmin:agencies')),
            counted_kpi('properties', 'fa-building', _('Prona'),
                        Property.objects.all(), 'created_at', period,
                        reverse('superadmin:properties')),
            counted_kpi('users', 'fa-users', _('Përdorues'),
                        User.objects.all(), 'date_joined', period,
                        reverse('superadmin:users')),
            counted_kpi('deals', 'fa-file-signature', _('Transaksione'),
                        Deal.objects.all(), 'created_at', period,
                        reverse('superadmin:reports')),
            money_kpi('volume', 'fa-coins', _('Vlera e transaksioneve'),
                      Deal.objects.all(), 'created_at', period,
                      reverse('superadmin:reports')),
        ]

    @staticmethod
    def property_activity(period):
        return property_activity(period, Property.objects.all())

    @staticmethod
    def revenue(period, metric='volume'):
        return revenue(period, Deal.objects.all(), metric)

    @staticmethod
    def property_status():
        return status_distribution(Property.objects.all())

    @staticmethod
    def property_types():
        return type_distribution(Property.objects.all())

    @staticmethod
    def top_locations(limit=8):
        return location_ranking(Property.objects.all(), limit)

    @staticmethod
    def agency_performance(metric='properties', limit=8):
        annotations = {
            'properties': Count('properties', distinct=True),
            'sold': Count('properties', filter=Q(properties__status='sold'), distinct=True),
            'rented': Count('properties', filter=Q(properties__status='rented'), distinct=True),
            'transactions': Count('deals', distinct=True),
            'volume': Coalesce(Sum('deals__price'), Value(0), output_field=DecimalField()),
        }
        if metric not in annotations:
            metric = 'properties'

        rows = (
            Agency.objects.annotate(score=annotations[metric])
            .filter(score__gt=0)
            .order_by('-score')[:limit]
        )
        return {
            'metric': metric,
            'money': metric == 'volume',
            'labels': [agency.name for agency in rows],
            'data': [float(agency.score) for agency in rows],
        }

    @staticmethod
    def user_growth(period):
        base = User.objects.all()
        owners = base.filter(agency__isnull=False)
        agents = base.filter(agent_profile__isnull=False)
        clients = base.filter(
            agency__isnull=True, agent_profile__isnull=True, is_superuser=False,
        )

        labels, clients_data = bucketed(clients, 'date_joined', period)
        _labels, agents_data = bucketed(agents, 'date_joined', period)
        _labels, owners_data = bucketed(owners, 'date_joined', period)

        return {
            'labels': labels,
            'series': [
                {'label': str(_('Klientë')), 'data': clients_data},
                {'label': str(_('Agjentë')), 'data': agents_data},
                {'label': str(_('Pronarë agjencie')), 'data': owners_data},
            ],
        }

    @staticmethod
    def recent_activity(limit=10):
        events = []

        for item in Property.objects.select_related('agency').order_by('-created_at')[:limit]:
            events.append({
                'at': item.created_at, 'icon': 'fa-building', 'tone': 'gold',
                'text': _('Prona %(title)s u listua') % {'title': item.title},
                'meta': item.agency.name if item.agency else '',
                'url': item.get_absolute_url(),
            })

        for item in Agency.objects.order_by('-created_at')[:limit]:
            events.append({
                'at': item.created_at, 'icon': 'fa-building-user', 'tone': 'info',
                'text': _('Agjencia %(name)s u regjistrua') % {'name': item.name},
                'meta': item.city or '',
                'url': reverse('superadmin:agency_overview', args=[item.pk]),
            })

        for item in Deal.objects.select_related('agency').order_by('-created_at')[:limit]:
            events.append({
                'at': item.created_at, 'icon': 'fa-file-signature', 'tone': 'success',
                'text': _('Marrëveshje e re: %(price)s') % {'price': format_money(item.price)},
                'meta': item.agency.name if item.agency else '',
                'url': (reverse('superadmin:agency_deals', args=[item.agency_id])
                        if item.agency_id else ''),
            })

        for item in Inquiry.objects.select_related('agency').order_by('-created_at')[:limit]:
            events.append({
                'at': item.created_at, 'icon': 'fa-inbox', 'tone': 'warning',
                'text': _('Kërkesë e re nga %(name)s') % {'name': item.name},
                'meta': item.agency.name if item.agency else '',
                'url': reverse('superadmin:leads'),
            })

        for item in PropertyValuation.objects.order_by('-created_at')[:limit]:
            events.append({
                'at': item.created_at, 'icon': 'fa-scale-balanced', 'tone': 'muted',
                'text': _('Kërkesë vlerësimi nga %(name)s') % {'name': item.full_name},
                'meta': item.address[:40],
                'url': reverse('superadmin:valuations'),
            })

        events.sort(key=lambda event: event['at'], reverse=True)
        return events[:limit]

    @staticmethod
    def pending_actions():
        items = [
            {
                'count': Agency.objects.filter(is_active=False).count(),
                'label': _('agjenci të pezulluara'),
                'url': reverse('superadmin:agencies') + '?status=inactive',
                'action': _('Shiko'), 'tone': 'danger',
                'icon': 'fa-building-circle-exclamation',
            },
            {
                'count': Inquiry.objects.filter(status=Inquiry.STATUS_NEW).count(),
                'label': _('kërkesa të reja'),
                'url': reverse('superadmin:leads') + '?status=new',
                'action': _('Shiko'), 'tone': 'warning', 'icon': 'fa-inbox',
            },
            {
                'count': PropertyValuation.objects.filter(status='new').count(),
                'label': _('vlerësime në pritje'),
                'url': reverse('superadmin:valuations') + '?status=new',
                'action': _('Shqyrto'), 'tone': 'gold', 'icon': 'fa-scale-balanced',
            },
            {
                'count': VisitRequest.objects.filter(status='pending').count(),
                'label': _('vizita në pritje'),
                'url': reverse('superadmin:properties'),
                'action': _('Shiko'), 'tone': 'info', 'icon': 'fa-calendar-check',
            },
            {
                'count': Testimonial.objects.filter(status=Testimonial.STATUS_PENDING).count(),
                'label': _('përshtypje për miratim'),
                'url': reverse('superadmin:testimonials') + '?status=pending',
                'action': _('Modero'), 'tone': 'gold', 'icon': 'fa-star',
            },
            {
                'count': Comment.objects.filter(approved=False).count(),
                'label': _('komente për miratim'),
                'url': reverse('superadmin:comments') + '?status=pending',
                'action': _('Modero'), 'tone': 'info', 'icon': 'fa-comments',
            },
            {
                'count': ContactMessage.objects.filter(status='new').count(),
                'label': _('mesazhe të palexuara'),
                'url': reverse('superadmin:messages') + '?status=new',
                'action': _('Lexo'), 'tone': 'muted', 'icon': 'fa-envelope',
            },
            {
                'count': JobApplication.objects.filter(status='new').count(),
                'label': _('aplikime të reja'),
                'url': reverse('superadmin:applications') + '?status=new',
                'action': _('Shqyrto'), 'tone': 'muted', 'icon': 'fa-briefcase',
            },
        ]
        return [item for item in items if item['count']]

    @classmethod
    def payload(cls, period, agency_metric='properties', revenue_metric='volume'):
        return {
            'period': period.key,
            'property_activity': cls.property_activity(period),
            'revenue': cls.revenue(period, revenue_metric),
            'property_status': cls.property_status(),
            'property_types': cls.property_types(),
            'agency_performance': cls.agency_performance(agency_metric),
            'user_growth': cls.user_growth(period),
            'top_locations': cls.top_locations(),
        }
