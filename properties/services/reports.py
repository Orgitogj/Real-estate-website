from django.db.models import Avg, Count, Sum
from django.utils import timezone

from ..models import Deal, Inquiry, Property


class ReportService:

    REPORTS = [
        ('overview',   'Përmbledhje agjencie'),
        ('properties', 'Raport pronash'),
        ('agents',     'Raport agjentësh'),
        ('leads',      'Raport kërkesash'),
        ('valuations', 'Raport vlerësimesh'),
        ('deals',      'Raport financiar'),
    ]

    @staticmethod
    def parse_range(request):
        today = timezone.localdate()
        date_from = request.GET.get('from') or str(today.replace(day=1))
        date_to = request.GET.get('to') or str(today)
        return date_from, date_to

    @staticmethod
    def properties_report(access_service):
        queryset = access_service.properties()
        by_type = list(
            queryset.values('type')
            .annotate(total=Count('id'), avg_price=Avg('price'), avg_area=Avg('area_m2'))
            .order_by('-total')
        )
        by_city = list(
            queryset.values('city')
            .annotate(total=Count('id'), avg_price=Avg('price'))
            .order_by('-total')
        )
        by_transaction = list(
            queryset.values('transaction').annotate(total=Count('id')).order_by('-total')
        )
        type_labels = dict(Property.TYPE_CHOICES)
        for row in by_type:
            row['label'] = type_labels.get(row['type'], row['type'])
        transaction_labels = dict(Property.TRANSACTION_CHOICES)
        for row in by_transaction:
            row['label'] = transaction_labels.get(row['transaction'], row['transaction'])

        return {
            'total':          queryset.count(),
            'active':         queryset.filter(available=True).count(),
            'featured':       queryset.filter(is_featured=True).count(),
            'total_value':    queryset.aggregate(v=Sum('price'))['v'] or 0,
            'average_price':  queryset.aggregate(v=Avg('price'))['v'] or 0,
            'average_area':   queryset.aggregate(v=Avg('area_m2'))['v'] or 0,
            'total_views':    queryset.aggregate(v=Sum('views_count'))['v'] or 0,
            'by_type':        by_type,
            'by_city':        by_city,
            'by_transaction': by_transaction,
        }

    @staticmethod
    def agents_report(access_service):
        rows = list(
            access_service.agent_performance().values(
                'id', 'full_name', 'email', 'phone', 'is_active',
                'active_props', 'total_deals', 'total_leads',
            )
        )
        return {
            'rows':   rows,
            'total':  len(rows),
            'active': len([r for r in rows if r['is_active']]),
        }

    @staticmethod
    def leads_report(access_service):
        queryset = access_service.inquiries()
        labels = dict(Inquiry.STATUS_CHOICES)
        by_status = list(queryset.values('status').annotate(total=Count('id')).order_by('-total'))
        for row in by_status:
            row['label'] = labels.get(row['status'], row['status'])
        return {
            'total':     queryset.count(),
            'new':       queryset.filter(status=Inquiry.STATUS_NEW).count(),
            'by_status': by_status,
            'recent':    queryset.order_by('-created_at')[:20],
        }

    @staticmethod
    def valuations_report(access_service):
        queryset = access_service.valuations()
        return {
            'total':     queryset.count(),
            'new':       queryset.filter(status='new').count(),
            'by_status': list(queryset.values('status').annotate(total=Count('id'))),
            'by_type':   list(queryset.values('prop_type').annotate(total=Count('id'))),
            'recent':    queryset.order_by('-created_at')[:20],
        }

    @staticmethod
    def deals_report(access_service, date_from=None, date_to=None, agent_id=None, prop_type=None):
        deals = access_service.deals()
        if date_from:
            deals = deals.filter(created_at__date__gte=date_from)
        if date_to:
            deals = deals.filter(created_at__date__lte=date_to)
        if agent_id:
            deals = deals.filter(agent_id=agent_id)
        if prop_type:
            deals = deals.filter(related_property__type=prop_type)

        total = deals.count()
        value = deals.aggregate(v=Sum('price'))['v'] or 0
        paid = deals.aggregate(v=Sum('paid'))['v'] or 0

        return {
            'total':        total,
            'total_value':  value,
            'total_paid':   paid,
            'outstanding':  value - paid,
            'average':      (value / total) if total else 0,
            'sales':        deals.filter(type=Deal.TYPE_SALE).count(),
            'rentals':      deals.filter(type=Deal.TYPE_RENT).count(),
            'performance':  list(
                deals.values('agent__full_name')
                .annotate(total=Count('id'), value=Sum('price'))
                .order_by('-value')
            ),
            'queryset':     deals,
        }

    @classmethod
    def build(cls, access_service, report_key, request=None):
        if report_key == 'properties':
            return cls.properties_report(access_service)
        if report_key == 'agents':
            return cls.agents_report(access_service)
        if report_key == 'leads':
            return cls.leads_report(access_service)
        if report_key == 'valuations':
            return cls.valuations_report(access_service)
        if report_key == 'deals':
            date_from, date_to = cls.parse_range(request) if request else (None, None)
            return cls.deals_report(access_service, date_from, date_to)
        return access_service.stats()
