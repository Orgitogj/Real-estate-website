from django.contrib.auth.models import User
from django.db import transaction
from django.db.models import Count, Q

from ..models import Agency, Agent, Property


class AgencyService:

    @staticmethod
    @transaction.atomic
    def create_with_owner(*, name, nipt, email, phone, password, description='', **extra):
        owner = User.objects.create_user(username=email, email=email, password=password)
        agency = Agency.objects.create(
            owner=owner,
            name=name,
            nipt=nipt,
            email=email,
            phone=phone,
            description=description,
            **extra,
        )
        return agency

    @staticmethod
    def list_with_stats(search='', status=''):
        queryset = Agency.objects.select_related('owner').annotate(
            agents_total=Count('agents', distinct=True),
            properties_total=Count('properties', distinct=True),
            leads_total=Count('inquiries', distinct=True),
        )
        if search:
            queryset = queryset.filter(
                Q(name__icontains=search) |
                Q(email__icontains=search) |
                Q(city__icontains=search) |
                Q(nipt__icontains=search)
            )
        if status == 'active':
            queryset = queryset.filter(is_active=True)
        elif status == 'inactive':
            queryset = queryset.filter(is_active=False)
        return queryset.order_by('name')

    @staticmethod
    def platform_stats():
        properties = Property.objects.all()
        return {
            'agencies_total':   Agency.objects.count(),
            'agencies_active':  Agency.objects.filter(is_active=True).count(),
            'agents_total':     Agent.objects.count(),
            'agents_active':    Agent.objects.filter(is_active=True).count(),
            'properties_total': properties.count(),
            'properties_live':  properties.filter(available=True).count(),
            'users_total':      User.objects.count(),
        }

    @staticmethod
    def public_directory(search=''):
        queryset = Agency.objects.filter(is_active=True).annotate(
            agents_total=Count('agents', filter=Q(agents__is_active=True), distinct=True),
            properties_total=Count('properties', filter=Q(properties__available=True), distinct=True),
        )
        if search:
            queryset = queryset.filter(Q(name__icontains=search) | Q(city__icontains=search))
        return queryset.order_by('name')
