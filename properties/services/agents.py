from django.contrib.auth.models import User
from django.db import transaction
from django.db.models import Count, Q

from ..models import Agent, Property


class AgentService:

    @staticmethod
    @transaction.atomic
    def create_with_user(*, agency, full_name, email, phone, password, **extra):
        user = User.objects.create_user(username=email, email=email, password=password)
        return Agent.objects.create(
            user=user,
            agency=agency,
            full_name=full_name,
            email=email,
            phone=phone,
            **extra,
        )

    @staticmethod
    @transaction.atomic
    def delete_with_user(agent):
        user = agent.user
        agent.delete()
        if user and not user.is_superuser:
            user.delete()

    @staticmethod
    def public_directory(search='', agency=None, specialization=''):
        queryset = Agent.objects.filter(is_active=True).select_related('agency').annotate(
            listings_total=Count('property', filter=Q(property__available=True), distinct=True),
        )
        if search:
            queryset = queryset.filter(
                Q(full_name__icontains=search) | Q(role__icontains=search)
            )
        if agency is not None:
            queryset = queryset.filter(agency=agency)
        if specialization:
            queryset = queryset.filter(specialization=specialization)
        return queryset.order_by('full_name')

    @staticmethod
    def stats(agent):
        listings = Property.objects.filter(agent=agent)
        return {
            'listings_total':  listings.count(),
            'listings_active': listings.filter(available=True).count(),
            'listings_sold':   listings.filter(status='sold').count(),
            'views_total':     sum(listings.values_list('views_count', flat=True)),
        }
