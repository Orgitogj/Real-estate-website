from django.db.models import Q
from django.urls import reverse
from django.utils.translation import gettext_lazy as _

from ..models import (
    Agent,
    Deal,
    Favorite,
    Inquiry,
    Property,
    PropertyValuation,
    VisitRequest,
)
from .analytics import PERIODS, bucketed, format_money
from .analytics_builders import (
    agent_ranking,
    counted_kpi,
    lead_funnel,
    leads_over_time,
    location_ranking,
    money_kpi,
    property_activity,
    revenue,
    status_distribution,
    transaction_split,
    type_distribution,
    views_ranking,
)

AGENCY_AGENT_METRICS = [
    ('properties', _('Prona')),
    ('active', _('Aktive')),
    ('sold', _('Të shitura')),
    ('leads', _('Kërkesa')),
    ('volume', _('Vlera')),
]

REVENUE_METRICS = [
    ('volume', _('Vlera')),
    ('transactions', _('Transaksione')),
    ('sales', _('Shitje')),
    ('rentals', _('Qira')),
]


class BaseRoleAnalytics:

    @staticmethod
    def periods():
        return PERIODS

    def kpis(self, period):
        raise NotImplementedError

    def payload(self, period, **options):
        raise NotImplementedError

    def recent_activity(self, limit=8):
        return []

    def pending_actions(self):
        return []


class AgencyAnalytics(BaseRoleAnalytics):

    def __init__(self, agency):
        self.agency = agency

    def properties(self):
        return Property.objects.for_agency(self.agency)

    def agents(self):
        return Agent.objects.filter(agency=self.agency)

    def deals(self):
        return Deal.objects.filter(agency=self.agency)

    def inquiries(self):
        return Inquiry.objects.filter(agency=self.agency)

    def visits(self):
        return VisitRequest.objects.filter(agent__agency=self.agency)

    def valuations(self):
        return PropertyValuation.objects.filter(agency=self.agency)

    def kpis(self, period):
        return [
            counted_kpi('properties', 'fa-building', _('Prona'),
                        self.properties(), 'created_at', period,
                        reverse('agency:properties')),
            counted_kpi('agents', 'fa-user-tie', _('Agjentë'),
                        self.agents(), 'created_at', period,
                        reverse('agency:agents')),
            counted_kpi('leads', 'fa-inbox', _('Kërkesa'),
                        self.inquiries(), 'created_at', period,
                        reverse('agency:leads')),
            counted_kpi('deals', 'fa-file-signature', _('Transaksione'),
                        self.deals(), 'created_at', period,
                        reverse('agency:deals')),
            money_kpi('volume', 'fa-coins', _('Vlera e transaksioneve'),
                      self.deals(), 'created_at', period,
                      reverse('agency:reports')),
        ]

    def payload(self, period, agent_metric='properties', revenue_metric='volume', **_options):
        properties = self.properties()
        return {
            'period': period.key,
            'property_activity': property_activity(period, properties),
            'revenue': revenue(period, self.deals(), revenue_metric),
            'property_status': status_distribution(properties),
            'property_types': type_distribution(properties),
            'agent_performance': agent_ranking(self.agents(), agent_metric),
            'leads_over_time': leads_over_time(period, self.inquiries(), self.visits()),
            'lead_funnel': lead_funnel(self.inquiries()),
            'top_locations': location_ranking(properties),
            'top_viewed': views_ranking(properties),
        }

    def recent_activity(self, limit=8):
        events = []

        for item in self.properties().order_by('-created_at')[:limit]:
            events.append({
                'at': item.created_at, 'icon': 'fa-building', 'tone': 'gold',
                'text': _('Prona %(title)s u listua') % {'title': item.title},
                'meta': item.agent.full_name if item.agent else '',
                'url': item.get_absolute_url(),
            })

        for item in self.inquiries().select_related('property').order_by('-created_at')[:limit]:
            events.append({
                'at': item.created_at, 'icon': 'fa-inbox', 'tone': 'warning',
                'text': _('Kërkesë e re nga %(name)s') % {'name': item.name},
                'meta': item.property.title[:40] if item.property else '',
                'url': reverse('agency:leads'),
            })

        for item in self.deals().order_by('-created_at')[:limit]:
            events.append({
                'at': item.created_at, 'icon': 'fa-file-signature', 'tone': 'success',
                'text': _('Marrëveshje e re: %(price)s') % {'price': format_money(item.price)},
                'meta': item.agent.full_name if item.agent else '',
                'url': reverse('agency:deals'),
            })

        for item in self.visits().order_by('-created_at')[:limit]:
            events.append({
                'at': item.created_at, 'icon': 'fa-calendar-check', 'tone': 'info',
                'text': _('Kërkesë vizite nga %(name)s') % {'name': item.name},
                'meta': item.property.title[:40] if item.property else '',
                'url': reverse('agency:visits'),
            })

        events.sort(key=lambda event: event['at'], reverse=True)
        return events[:limit]

    def pending_actions(self):
        items = [
            {
                'count': self.inquiries().filter(status=Inquiry.STATUS_NEW).count(),
                'label': _('kërkesa të reja'),
                'url': reverse('agency:leads') + '?status=new',
                'action': _('Përgjigju'), 'tone': 'warning', 'icon': 'fa-inbox',
            },
            {
                'count': self.visits().filter(status='pending').count(),
                'label': _('vizita në pritje'),
                'url': reverse('agency:visits') + '?status=pending',
                'action': _('Shiko'), 'tone': 'info', 'icon': 'fa-calendar-check',
            },
            {
                'count': self.valuations().filter(status='new').count(),
                'label': _('vlerësime në pritje'),
                'url': reverse('agency:valuations') + '?status=new',
                'action': _('Shqyrto'), 'tone': 'gold', 'icon': 'fa-scale-balanced',
            },
            {
                'count': self.deals().filter(payment_status='overdue').count(),
                'label': _('pagesa të vonuara'),
                'url': reverse('agency:deals'),
                'action': _('Shiko'), 'tone': 'danger', 'icon': 'fa-triangle-exclamation',
            },
            {
                'count': self.properties().filter(available=False).count(),
                'label': _('prona jo aktive'),
                'url': reverse('agency:properties') + '?status=sold',
                'action': _('Shiko'), 'tone': 'muted', 'icon': 'fa-eye-slash',
            },
            {
                'count': self.agents().filter(is_active=False).count(),
                'label': _('agjentë joaktivë'),
                'url': reverse('agency:agents'),
                'action': _('Shiko'), 'tone': 'muted', 'icon': 'fa-user-slash',
            },
        ]
        return [item for item in items if item['count']]


class AgentAnalytics(BaseRoleAnalytics):

    def __init__(self, agent):
        self.agent = agent

    def properties(self):
        return Property.objects.filter(agent=self.agent)

    def deals(self):
        return Deal.objects.filter(agent=self.agent)

    def inquiries(self):
        return Inquiry.objects.filter(agent=self.agent)

    def visits(self):
        return VisitRequest.objects.filter(agent=self.agent)

    def kpis(self, period):
        properties = self.properties()
        views = sum(properties.values_list('views_count', flat=True))

        listings = counted_kpi('properties', 'fa-building', _('Pronat e mia'),
                               properties, 'created_at', period,
                               reverse('agent:properties'))
        leads = counted_kpi('leads', 'fa-inbox', _('Kërkesa'),
                            self.inquiries(), 'created_at', period,
                            reverse('agent:leads'))
        visits = counted_kpi('visits', 'fa-calendar-check', _('Vizita'),
                             self.visits(), 'created_at', period,
                             reverse('agent:visits'))
        deals = counted_kpi('deals', 'fa-file-signature', _('Marrëveshje'),
                            self.deals(), 'created_at', period)

        _labels, spark = bucketed(properties, 'created_at', period)
        views_kpi = {
            'key': 'views', 'icon': 'fa-eye', 'label': _('Shikime totale'),
            'total': views, 'new': views, 'delta': 0.0, 'spark': spark,
            'money': False, 'url': reverse('agent:properties'),
        }

        return [listings, leads, visits, deals, views_kpi]

    def payload(self, period, revenue_metric='volume', **_options):
        properties = self.properties()
        return {
            'period': period.key,
            'property_activity': property_activity(period, properties),
            'revenue': revenue(period, self.deals(), revenue_metric),
            'property_status': status_distribution(properties),
            'property_types': type_distribution(properties),
            'transaction_split': transaction_split(properties),
            'leads_over_time': leads_over_time(period, self.inquiries(), self.visits()),
            'lead_funnel': lead_funnel(self.inquiries()),
            'top_locations': location_ranking(properties),
            'top_viewed': views_ranking(properties),
        }

    def recent_activity(self, limit=8):
        events = []

        for item in self.inquiries().select_related('property').order_by('-created_at')[:limit]:
            events.append({
                'at': item.created_at, 'icon': 'fa-inbox', 'tone': 'warning',
                'text': _('Kërkesë e re nga %(name)s') % {'name': item.name},
                'meta': item.property.title[:40] if item.property else '',
                'url': reverse('agent:leads'),
            })

        for item in self.visits().select_related('property').order_by('-created_at')[:limit]:
            events.append({
                'at': item.created_at, 'icon': 'fa-calendar-check', 'tone': 'info',
                'text': _('Kërkesë vizite nga %(name)s') % {'name': item.name},
                'meta': item.property.title[:40] if item.property else '',
                'url': reverse('agent:visits'),
            })

        for item in self.properties().order_by('-created_at')[:limit]:
            events.append({
                'at': item.created_at, 'icon': 'fa-building', 'tone': 'gold',
                'text': _('Prona %(title)s u listua') % {'title': item.title},
                'meta': item.city,
                'url': item.get_absolute_url(),
            })

        events.sort(key=lambda event: event['at'], reverse=True)
        return events[:limit]

    def pending_actions(self):
        items = [
            {
                'count': self.inquiries().filter(status=Inquiry.STATUS_NEW).count(),
                'label': _('kërkesa të reja'),
                'url': reverse('agent:leads') + '?status=new',
                'action': _('Përgjigju'), 'tone': 'warning', 'icon': 'fa-inbox',
            },
            {
                'count': self.visits().filter(status='pending').count(),
                'label': _('vizita në pritje'),
                'url': reverse('agent:visits') + '?status=pending',
                'action': _('Konfirmo'), 'tone': 'info', 'icon': 'fa-calendar-check',
            },
            {
                'count': self.properties().filter(available=True, image='').count(),
                'label': _('prona pa foto kryesore'),
                'url': reverse('agent:properties'),
                'action': _('Plotëso'), 'tone': 'gold', 'icon': 'fa-image',
            },
            {
                'count': self.properties().filter(latitude__isnull=True).count(),
                'label': _('prona pa koordinata'),
                'url': reverse('agent:properties'),
                'action': _('Plotëso'), 'tone': 'muted', 'icon': 'fa-location-dot',
            },
        ]
        return [item for item in items if item['count']]


class AccountAnalytics(BaseRoleAnalytics):

    def __init__(self, user):
        self.user = user

    def favorites(self):
        return Favorite.objects.filter(user=self.user)

    def saved_properties(self):
        return Property.objects.filter(favorited_by__user=self.user)

    def inquiries(self):
        return Inquiry.objects.filter(user=self.user)

    def visits(self):
        match = Q(user=self.user)
        if self.user.email:
            match |= Q(email__iexact=self.user.email)
        return VisitRequest.objects.filter(match)

    def kpis(self, period):
        answered = self.inquiries().exclude(reply='').count()
        _labels, spark = bucketed(self.inquiries(), 'created_at', period)

        return [
            counted_kpi('favorites', 'fa-heart', _('Prona të ruajtura'),
                        self.favorites(), 'created_at', period,
                        reverse('account:favorites')),
            counted_kpi('inquiries', 'fa-paper-plane', _('Kërkesa'),
                        self.inquiries(), 'created_at', period,
                        reverse('account:inquiries')),
            counted_kpi('visits', 'fa-calendar-check', _('Vizita'),
                        self.visits(), 'created_at', period,
                        reverse('account:visits')),
            {
                'key': 'answered', 'icon': 'fa-reply', 'label': _('Përgjigje të marra'),
                'total': answered, 'new': answered, 'delta': 0.0, 'spark': spark,
                'money': False, 'url': reverse('account:inquiries'),
            },
        ]

    def payload(self, period, **_options):
        saved = self.saved_properties()
        return {
            'period': period.key,
            'saved_activity': {
                'labels': bucketed(self.favorites(), 'created_at', period)[0],
                'series': [
                    {'label': str(_('Të ruajtura')),
                     'data': bucketed(self.favorites(), 'created_at', period)[1]},
                    {'label': str(_('Kërkesa')),
                     'data': bucketed(self.inquiries(), 'created_at', period)[1]},
                ],
            },
            'saved_types': type_distribution(saved),
            'saved_transaction': transaction_split(saved),
            'top_locations': location_ranking(saved, limit=6),
            'lead_funnel': lead_funnel(self.inquiries()),
        }

    def recent_activity(self, limit=8):
        events = []

        for item in self.favorites().select_related('property')[:limit]:
            if not item.property_id:
                continue
            events.append({
                'at': item.created_at, 'icon': 'fa-heart', 'tone': 'gold',
                'text': _('Ruajtët pronën %(title)s') % {'title': item.property.title},
                'meta': item.property.city,
                'url': item.property.get_absolute_url(),
            })

        for item in self.inquiries().select_related('property').order_by('-created_at')[:limit]:
            events.append({
                'at': item.created_at, 'icon': 'fa-paper-plane', 'tone': 'info',
                'text': _('Dërguat një kërkesë për %(title)s') % {
                    'title': item.property.title if item.property else '—'},
                'meta': str(item.get_status_display()),
                'url': reverse('account:inquiries'),
            })

        for item in self.visits().select_related('property').order_by('-created_at')[:limit]:
            events.append({
                'at': item.created_at, 'icon': 'fa-calendar-check', 'tone': 'success',
                'text': _('Kërkuat një vizitë për %(title)s') % {'title': item.property.title},
                'meta': str(item.get_status_display()),
                'url': reverse('account:visits'),
            })

        events.sort(key=lambda event: event['at'], reverse=True)
        return events[:limit]

    def pending_actions(self):
        items = [
            {
                'count': self.inquiries().filter(reply='').count(),
                'label': _('kërkesa pa përgjigje'),
                'url': reverse('account:inquiries'),
                'action': _('Shiko'), 'tone': 'warning', 'icon': 'fa-hourglass-half',
            },
            {
                'count': self.visits().filter(status='pending').count(),
                'label': _('vizita në pritje konfirmimi'),
                'url': reverse('account:visits'),
                'action': _('Shiko'), 'tone': 'info', 'icon': 'fa-calendar-check',
            },
            {
                'count': self.favorites().count(),
                'label': _('prona të ruajtura'),
                'url': reverse('account:favorites'),
                'action': _('Hap'), 'tone': 'gold', 'icon': 'fa-heart',
            },
        ]
        return [item for item in items if item['count']]
